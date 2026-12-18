import json
import os
import re
import boto3

ID = re.compile(r"[0-9a-f]{32}")


def sqs_worker(event, _ctx):
    """Consume buffered scan requests from SQS and start idempotent Step Functions executions."""
    sfn = boto3.client("stepfunctions")
    failures = []
    for rec in event.get("Records", []):
        try:
            payload = json.loads(rec["body"])
            scan_id = str(payload["scanId"])
            if not ID.fullmatch(scan_id):
                raise ValueError("bad scanId")
            try:
                sfn.start_execution(stateMachineArn=os.environ["MACHINE"], name=scan_id, input=json.dumps(payload))
            except sfn.exceptions.ExecutionAlreadyExists:
                pass
        except Exception:
            failures.append({"itemIdentifier": rec["messageId"]})
    return {"batchItemFailures": failures}
