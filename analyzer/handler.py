"""Lambda entry points. analyze runs in an isolated subnet with no internet route."""
import hashlib
import json
import os
import shutil
import tempfile
import time
import boto3
from explain import explain
from official_signers import load_signers
from rules import RULES_VERSION, evaluate, merge_second_signal


def table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE"])


def save(scan_id, **item):
    table().put_item(Item={"pk": f"SCAN#{scan_id}", "sk": "RESULT", "expires": int(time.time()) + 86400, **item})


def _analyze_sample_zip(event):
    import pyzipper
    from extract import MAX_UNPACKED, extract

    sha256 = str(event["sha256"]).lower()
    bucket = os.environ["SAMPLES_BUCKET"]
    s3 = boto3.client("s3")
    facts_key = f"facts/{sha256}.json"
    if not event.get("force"):
        try:
            obj = s3.get_object(Bucket=bucket, Key=facts_key)
            return {"sha256": sha256, "facts": json.loads(obj["Body"].read()), "cached": True}
        except s3.exceptions.NoSuchKey:
            pass
    zip_key = event.get("key") or f"zips/{sha256}.zip"
    pwd = os.environ.get("SAMPLE_ZIP_PASSWORD", "infected").encode()
    tmp_dir = "/tmp" if os.path.isdir("/tmp") else tempfile.gettempdir()
    with tempfile.TemporaryDirectory(dir=tmp_dir) as d:
        zf_path = os.path.join(d, "sample.zip")
        apk_path = os.path.join(d, "sample.apk")
        s3.download_file(bucket, zip_key, zf_path)
        with pyzipper.AESZipFile(zf_path) as z:
            z.setpassword(pwd)
            infos = [i for i in z.infolist() if not i.is_dir()]
            if not infos:
                raise ValueError("empty archive")
            apks = [i for i in infos if i.filename.lower().endswith(".apk")]
            entry = max(apks or infos, key=lambda i: i.file_size)
            if entry.file_size > MAX_UNPACKED:
                raise ValueError("archive entry too large to analyse")
            with z.open(entry) as src, open(apk_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
        facts = extract(apk_path, event.get("name", entry.filename))
    s3.put_object(Bucket=bucket, Key=facts_key, Body=json.dumps(facts).encode(), ServerSideEncryption="AES256")
    res = evaluate(facts)
    s3.put_object(Bucket=bucket, Key=f"eval/features/{sha256}.json",
                  Body=json.dumps({"facts": facts, "result": res}).encode(), ServerSideEncryption="AES256")
    return {"sha256": sha256, "facts": facts, "cached": False}


def analyze(event, _ctx):
    if event.get("mode") == "sample_zip":
        return _analyze_sample_zip(event)
    from extract import extract
    tmp_dir = "/tmp" if os.path.isdir("/tmp") else tempfile.gettempdir()
    name = event.get("name", "")
    with tempfile.TemporaryDirectory(dir=tmp_dir) as d:
        apk_path = os.path.join(d, "upload.apk")
        boto3.client("s3").download_file(os.environ["BUCKET"], event["key"], apk_path)
        with open(apk_path, "rb") as fp:
            sha = hashlib.file_digest(fp, "sha256").hexdigest()
        cached_item = None
        if not event.get("nocache"):
            try:
                cached_item = table().get_item(Key={"pk": f"CACHE#{sha}#{RULES_VERSION}", "sk": "RESULT"}).get("Item")
            except Exception:
                cached_item = None
        signers = load_signers(table())
        if cached_item and "facts" in cached_item:
            facts = {**cached_item["facts"], "name": name}
            return {"scanId": event["scanId"], "key": event["key"], "facts": facts,
                    "result": evaluate(facts, signers=signers), "cached": True}
        facts = extract(apk_path, name)
    return {"scanId": event["scanId"], "key": event["key"], "facts": facts, "result": evaluate(facts, signers=signers), "cached": False}


def _read_gd_tag(key: str | None) -> str | None:
    if not key or not os.environ.get("BUCKET"):
        return None
    try:
        tags = boto3.client("s3").get_object_tagging(Bucket=os.environ["BUCKET"], Key=key).get("TagSet", [])
        for t in tags:
            if t.get("Key") == "GuardDutyMalwareScanStatus":
                return t.get("Value")
    except Exception:
        return None
    return None


def check_tag(event, _ctx):
    """Poll GuardDutyMalwareScanStatus object tag in Step Functions."""
    checks = int(event.get("gd_checks", 0)) + 1
    gd_status = _read_gd_tag(event.get("key"))
    return {**event, "gd_status": gd_status, "gd_checks": checks, "gd_ready": bool(gd_status) or checks >= 6}


def _bedrock_reword(explanation: dict, verdict: str) -> dict | None:
    """Optional plain-language rewording behind Bedrock Guardrails. Fixed text is always the fallback."""
    gid = os.environ.get("GUARDRAIL_ID")
    gver = os.environ.get("GUARDRAIL_VERSION")
    mid = os.environ.get("REWORD_MODEL_ID")
    if not (gid and gver and mid) or verdict == "none_found":
        return None
    try:
        br = boto3.client("bedrock-runtime")
        prompt = (
            "Rewrite this warning in one short, calm sentence each in English and Hindi for an older relative. "
            "Do not use technical jargon. Keep the exact caution meaning. Return JSON with keys en and hi only.\n"
            f"English: {explanation['en']['headline']} {' '.join(explanation['en']['reasons'])}\n"
            f"Hindi: {explanation['hi']['headline']} {' '.join(explanation['hi']['reasons'])}"
        )
        resp = br.converse(
            modelId=mid,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            guardrailConfig={"guardrailIdentifier": gid, "guardrailVersion": gver},
            inferenceConfig={"maxTokens": 180, "temperature": 0.2},
        )
        if resp.get("stopReason") == "guardrail_intervened":
            return None
        txt = resp["output"]["message"]["content"][0]["text"].strip()
        s, e = txt.find("{"), txt.rfind("}")
        if s >= 0 and e > s:
            parsed = json.loads(txt[s : e + 1])
            if isinstance(parsed.get("en"), str) and isinstance(parsed.get("hi"), str):
                return {"en": parsed["en"][:280], "hi": parsed["hi"][:280]}
    except Exception:
        return None
    return None


def finish(event, _ctx):
    """Link shared indicators, merge GuardDuty signal, explain, store."""
    facts, scan_id = event["facts"], event["scanId"]
    gd_status = event.get("gd_status") or _read_gd_tag(event.get("key"))
    result = merge_second_signal(event["result"], gd_status)
    ignore = {c.strip() for c in os.environ.get("IGNORE_CERTS", "").split(",") if c.strip()}
    found = [("cert", c) for c in facts["certs"] if c not in ignore] + [("host", h) for h in facts["hosts"]]
    related = set()
    for kind, value in found:
        pk = f"IND#{kind}#{value}"
        rows = table().query(KeyConditionExpression="pk = :p", ExpressionAttributeValues={":p": pk}, Limit=25)["Items"]
        related |= {r["sk"] for r in rows if r["sk"] != facts["sha256"]}
        if result["verdict"] == "danger_signs":
            table().put_item(Item={"pk": pk, "sk": facts["sha256"]})
    explanation = explain(result)
    reworded = _bedrock_reword(explanation, result["verdict"])
    extra = {"reworded": reworded} if reworded else {}
    save(scan_id, status="done", result=result, explanation=explanation, sha256=facts["sha256"],
         related=len(related), guardduty_status=gd_status or "TIMEOUT",
         cached=bool(event.get("cached", False)), **extra)
    # Cache extracted facts (excluding file name) by sha256 + rules_version for 24h
    cached_facts = {k: v for k, v in facts.items() if k != "name"}
    table().put_item(Item={
        "pk": f"CACHE#{facts['sha256']}#{result.get('rules_version', RULES_VERSION)}",
        "sk": "RESULT",
        "expires": int(time.time()) + 86400,
        "facts": cached_facts,
        "result": result,
    })
    return {"scanId": scan_id}


def failed(event, _ctx):
    gd_status = event.get("gd_status") or _read_gd_tag(event.get("key"))
    result = merge_second_signal({"verdict": "could_not_check", "rules": []}, gd_status)
    save(event["scanId"], status="done", result=result, explanation=explain(result),
         guardduty_status=gd_status or "TIMEOUT")
    return {"scanId": event["scanId"]}
