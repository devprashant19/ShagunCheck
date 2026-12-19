"""Daily S3 retention auditor proving zero uploaded APK objects persist beyond 24 hours (F50)."""
import datetime
import json
import os
import boto3


def handler(_event, _ctx):
    s3 = boto3.client("s3")
    uploads_bucket = os.environ["UPLOADS_BUCKET"]
    trends_bucket = os.environ["TRENDS_BUCKET"]
    topic_arn = os.environ.get("ALERTS_TOPIC", "")
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)

    stale_keys: list[str] = []
    scanned = 0
    for prefix in ("incoming/", "reports/"):
        paginator = s3.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=uploads_bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                scanned += 1
                lm = obj["LastModified"]
                if lm.tzinfo is None:
                    lm = lm.replace(tzinfo=datetime.timezone.utc)
                if lm < cutoff:
                    stale_keys.append(obj["Key"])

    if stale_keys:
        for k in stale_keys:
            s3.delete_object(Bucket=uploads_bucket, Key=k)
        if topic_arn:
            boto3.client("sns").publish(
                TopicArn=topic_arn,
                Subject="Shagun Check Retention Auditor Alert",
                Message=f"Removed {len(stale_keys)} upload object(s) exceeding 24h retention.",
            )

    day = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    receipt = {
        "date": day,
        "scanned_objects": scanned,
        "stale_objects_over_24h": len(stale_keys),
        "remediated": len(stale_keys),
        "compliant": len(stale_keys) == 0,
    }
    s3.put_object(
        Bucket=trends_bucket,
        Key=f"retention-audit/{day}.json",
        Body=json.dumps(receipt, indent=2).encode("utf-8"),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )
    return receipt
