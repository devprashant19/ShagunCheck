import base64
import json
import os
import re
import sys
import uuid
from pathlib import Path
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from explain import explain
from links import collect_links
from official_signers import load_signers
from pdf_pack import build_complaint_pdf
from rules import RULES_VERSION, evaluate
from sqs_worker import sqs_worker  # noqa: F401

ID = re.compile(r"[0-9a-f]{32}")
SHA256 = re.compile(r"[0-9a-f]{64}")
MAX_BYTES = 100 * 1024 * 1024


def s3_client():
    # regional endpoint, so browser uploads are not redirected (which breaks CORS)
    region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
    return boto3.client(
        "s3",
        region_name=region,
        endpoint_url=f"https://s3.{region}.amazonaws.com",
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


def reply(code, body):
    return {
        "statusCode": code,
        "headers": {
            "Access-Control-Allow-Origin": os.environ.get("ALLOW_ORIGIN", "*"),
            "Content-Type": "application/json",
        },
        "body": json.dumps(body, default=int, ensure_ascii=False),
    }


def _is_operator(event: dict) -> bool:
    """Allow API Gateway AWS_IAM callers or verified OPERATOR_KEY header in unit tests."""
    ident = (event.get("requestContext") or {}).get("identity") or {}
    if ident.get("userArn"):
        return True
    expected = os.environ.get("OPERATOR_KEY", "")
    if not expected:
        return False
    hdrs = {str(k).lower(): v for k, v in (event.get("headers") or {}).items()}
    return hdrs.get("x-operator-key") == expected


def handler(event, _ctx):
    method, path = event["httpMethod"], event["resource"]
    if method == "POST" and path == "/uploads":
        scan_id = uuid.uuid4().hex
        post = s3_client().generate_presigned_post(
            os.environ["BUCKET"],
            f"incoming/{scan_id}",
            Conditions=[["content-length-range", 1, MAX_BYTES]],
            ExpiresIn=300,
        )
        return reply(201, {"scanId": scan_id, "upload": post})

    if method == "POST" and path == "/scans":
        try:
            body = json.loads(event.get("body") or "{}")
            scan_id, name = str(body["scanId"]), str(body.get("name", ""))[:120]
        except (ValueError, KeyError, TypeError, AttributeError):
            return reply(400, {"error": "scanId is required"})
        if not ID.fullmatch(scan_id):
            return reply(400, {"error": "bad scanId"})
        payload = {"scanId": scan_id, "key": f"incoming/{scan_id}", "name": name}
        queue_url = os.environ.get("QUEUE_URL")
        if queue_url:
            boto3.client("sqs").send_message(QueueUrl=queue_url, MessageBody=json.dumps(payload))
        else:
            sfn = boto3.client("stepfunctions")
            try:  # execution name = scanId, so a retry cannot start a second run
                sfn.start_execution(stateMachineArn=os.environ["MACHINE"], name=scan_id, input=json.dumps(payload))
            except sfn.exceptions.ExecutionAlreadyExists:
                pass
        return reply(202, {"scanId": scan_id})

    if method == "POST" and path == "/scans/lookup":
        try:
            body = json.loads(event.get("body") or "{}")
            sha = str(body["sha256"]).strip().lower()
            name = str(body.get("name", ""))[:120]
        except (ValueError, KeyError, TypeError, AttributeError):
            return reply(400, {"error": "sha256 is required"})
        if not SHA256.fullmatch(sha):
            return reply(400, {"error": "bad sha256"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        cached = tbl.get_item(Key={"pk": f"CACHE#{sha}#{RULES_VERSION}", "sk": "RESULT"}).get("Item")
        if not cached or "facts" not in cached:
            return reply(200, {"hit": False})
        facts = {**cached["facts"], "name": name}
        signers = load_signers(tbl)
        result = evaluate(facts, signers=signers)
        ignore = {c.strip() for c in os.environ.get("IGNORE_CERTS", "").split(",") if c.strip()}
        related, links = collect_links(tbl, facts, ignore_certs=ignore)
        return reply(
            200,
            {
                "hit": True,
                "skipped_upload": True,
                "cached": True,
                "status": "done",
                "scanId": sha[:32],
                "result": result,
                "explanation": explain(result),
                "related": len(related),
                "links": links,
            },
        )

    if method == "GET" and path == "/scans/{id}":
        scan_id = event["pathParameters"]["id"]
        if not ID.fullmatch(scan_id):
            return reply(400, {"error": "bad scanId"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(
            Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"}
        ).get("Item")
        if not item:
            return reply(200, {"status": "running"})
        keys = ("status", "result", "explanation", "reworded", "related", "links", "guardduty_status", "cached")
        return reply(200, {k: item[k] for k in keys if k in item})

    if method == "DELETE" and path == "/scans/{id}":
        scan_id = event["pathParameters"]["id"]
        if not ID.fullmatch(scan_id):
            return reply(400, {"error": "bad scanId"})
        try:
            s3_client().delete_object(Bucket=os.environ["BUCKET"], Key=f"incoming/{scan_id}")
        except ClientError:
            pass
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).delete_item(Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"})
        return reply(200, {"deleted": True, "scanId": scan_id})

    if method == "POST" and path == "/reports/pdf":
        try:
            body = json.loads(event.get("body") or "{}")
            if not isinstance(body, dict):
                raise ValueError("object expected")
        except (ValueError, TypeError):
            return reply(400, {"error": "valid json object is required"})
        scan_item = None
        scan_id = str(body.get("scanId", "")).strip()
        if scan_id:
            if not ID.fullmatch(scan_id):
                return reply(400, {"error": "bad scanId"})
            scan_item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(
                Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"}
            ).get("Item")
        clean = {
            k: str(body.get(k, "")).strip()[:240]
            for k in ("complainant_name", "bank_name", "utr", "amount", "incident_date", "app_name", "notes")
        }
        pdf_bytes = build_complaint_pdf(clean, scan_item=scan_item)
        key = f"reports/{uuid.uuid4().hex}.pdf"
        s3 = s3_client()
        s3.put_object(Bucket=os.environ["BUCKET"], Key=key, Body=pdf_bytes, ContentType="application/pdf")
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": os.environ["BUCKET"], "Key": key, "ResponseContentDisposition": 'attachment; filename="shagun-complaint-pack.pdf"'},
            ExpiresIn=900,
        )
        return reply(201, {"url": url, "key": key, "expiresIn": 900, "filename": "shagun-complaint-pack.pdf"})

    if method == "POST" and path == "/drafts/{id}/submit":
        if not _is_operator(event):
            return reply(403, {"error": "operator authorization required"})
        did = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(did):
            return reply(400, {"error": "bad draftId"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"DRAFT#{did}", "sk": "REPORT"}).get("Item")
        if not item:
            return reply(404, {"error": "draft not found"})
        if item.get("approved"):
            return reply(409, {"error": "already approved"})
        sfn = boto3.client("stepfunctions")
        sfn.start_execution(stateMachineArn=os.environ["APPROVAL_MACHINE"], input=json.dumps({"draftId": did}))
        return reply(202, {"draftId": did, "status": "pending_approval"})

    if method == "POST" and path == "/drafts/{id}/approve":
        if not _is_operator(event):
            return reply(403, {"error": "operator authorization required"})
        did = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(did):
            return reply(400, {"error": "bad draftId"})
        try:
            body = json.loads(event.get("body") or "{}")
            decision = str(body["decision"]).lower()
            reviewer = str(body.get("reviewer", "operator"))[:80]
        except (ValueError, KeyError, TypeError, AttributeError):
            return reply(400, {"error": "decision is required"})
        if decision not in ("approve", "reject"):
            return reply(400, {"error": "decision must be approve or reject"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"DRAFT#{did}", "sk": "REPORT"}).get("Item")
        if not item or not item.get("task_token"):
            return reply(409, {"error": "draft is not awaiting human approval"})
        sfn = boto3.client("stepfunctions")
        sfn.send_task_success(
            taskToken=item["task_token"],
            output=json.dumps({"draftId": did, "decision": decision, "reviewer": reviewer}),
        )
        return reply(200, {"draftId": did, "status": "ready" if decision == "approve" else "rejected"})

    if method == "POST" and path == "/voice":
        try:
            body = json.loads(event.get("body") or "{}")
            text = str(body["text"]).strip()[:600]
            lang = "hi-IN" if body.get("lang") == "hi" else "en-IN"
        except (ValueError, KeyError, TypeError, AttributeError):
            return reply(400, {"error": "text is required"})
        if not text:
            return reply(400, {"error": "text is required"})
        audio = boto3.client("polly").synthesize_speech(
            VoiceId="Kajal", Engine="neural", LanguageCode=lang, OutputFormat="mp3", Text=text
        )["AudioStream"].read()
        return reply(200, {"audio_b64": base64.b64encode(audio).decode("ascii"), "contentType": "audio/mpeg"})

    return reply(404, {"error": "not found"})
