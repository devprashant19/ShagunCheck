"""Operator-only sample ingest. Runs outside the isolated VPC, fetches AES zip from MalwareBazaar, stores as-is in private S3."""
import json
import os
import re
import urllib.parse
import urllib.request
import boto3
from botocore.exceptions import ClientError

SHA256 = re.compile(r"^[0-9a-f]{64}$")
MB_URL = "https://mb-api.abuse.ch/api/v1/"
_AUTH_KEY = None


def auth_key() -> str:
    global _AUTH_KEY
    if _AUTH_KEY is None:
        raw = boto3.client("secretsmanager").get_secret_value(SecretId=os.environ["MB_SECRET"])["SecretString"]
        _AUTH_KEY = json.loads(raw)["auth_key"]
    return _AUTH_KEY


def handler(event, _ctx):
    sha256 = str((event or {}).get("sha256", "")).strip().lower()
    if not SHA256.fullmatch(sha256):
        raise ValueError("valid 64-hex sha256 is required")
    bucket = os.environ["SAMPLES_BUCKET"]
    split = str((event or {}).get("set", "")).strip().lower()
    key = f"{split}/{sha256}.zip" if split in ("develop", "test") else f"zips/{sha256}.zip"
    s3 = boto3.client("s3")
    try:
        s3.head_object(Bucket=bucket, Key=key)
        return {"sha256": sha256, "bucket": bucket, "key": key, "cached": True}
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("404", "NoSuchKey"):
            raise
    req = urllib.request.Request(
        MB_URL,
        data=urllib.parse.urlencode({"query": "get_file", "sha256_hash": sha256}).encode(),
        headers={"Auth-Key": auth_key(), "User-Agent": "ShagunCheck-Ingest/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        blob = resp.read()
    if not blob.startswith(b"PK"):
        raise RuntimeError(f"MalwareBazaar did not return a zip archive for {sha256}: {blob[:120]!r}")
    s3.put_object(Bucket=bucket, Key=key, Body=blob, ServerSideEncryption="AES256")
    return {"sha256": sha256, "bucket": bucket, "key": key, "cached": False, "bytes": len(blob)}
