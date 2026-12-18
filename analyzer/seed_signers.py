"""Seed verified official signing certificates into DynamoDB SIGNER# records on deploy."""
import os
import boto3
from official_signers import VERIFIED_SIGNERS


def handler(_event, _ctx):
    tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
    for pkg, info in VERIFIED_SIGNERS.items():
        tbl.put_item(
            Item={
                "pk": f"SIGNER#{pkg}",
                "sk": "META",
                "package": pkg,
                "publisher": info["publisher"],
                "aliases": info["aliases"],
                "certs": info["certs"],
                "source": info["source"],
            }
        )
    return {"seeded": len(VERIFIED_SIGNERS)}
