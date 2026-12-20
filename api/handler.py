import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
import urllib.request
import uuid
from pathlib import Path
import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.config import Config
from botocore.exceptions import ClientError

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from explain import explain
from links import collect_links
from official_signers import load_signers
from pdf_pack import build_complaint_pdf
from rules import RULES_VERSION, evaluate, get_runtime_rules_config
from scam_text import evaluate_text, evaluate_url, explain_upi, redact_pii, voice_triage
from sqs_worker import sqs_worker  # noqa: F401

ID = re.compile(r"[0-9a-f]{32}")
SHA256 = re.compile(r"[0-9a-f]{64}")
ANON_TOK = re.compile(r"[0-9a-f]{16}")
HELPER_TOK = re.compile(r"[0-9a-f]{32}\.[0-9a-f]{16}")
JOB_ID = re.compile(r"shagun-[0-9a-f]{16,32}")
PRACTICE_SHA256 = hashlib.sha256(b"SHAGUNCHECK-PRACTICE-DECOY-V1").hexdigest()
MAX_BYTES = 100 * 1024 * 1024
TRANSLATE_LANGS = {"mr", "ta", "te", "bn", "gu", "hi", "en"}
TREND_MIN_COUNT = 5


def s3_client():
    # regional endpoint, so browser uploads are not redirected (which breaks CORS)
    region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
    return boto3.client(
        "s3",
        region_name=region,
        endpoint_url=f"https://s3.{region}.amazonaws.com",
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


def reply(code, body, ref_id=None):
    hdrs = {
        "Access-Control-Allow-Origin": os.environ.get("ALLOW_ORIGIN", "*"),
        "Content-Type": "application/json",
    }
    if ref_id:
        hdrs["X-Ref-Id"] = ref_id
    return {
        "statusCode": code,
        "headers": hdrs,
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


def _helper_sig(raw_id: str) -> str:
    secret = (os.environ.get("HELPER_SECRET") or os.environ.get("TABLE", "shagun")).encode()
    return hmac.new(secret, raw_id.encode(), hashlib.sha256).hexdigest()[:16]


def _fetch_transcript_json(uri: str) -> dict:
    with urllib.request.urlopen(uri, timeout=20) as r:
        return json.loads(r.read())


def _json_body(event) -> dict:
    body = json.loads(event.get("body") or "{}")
    if not isinstance(body, dict):
        raise ValueError("object expected")
    return body


def _ref_id(event: dict, ctx) -> str:
    hdrs = {str(k).lower(): v for k, v in (event.get("headers") or {}).items()}
    xray = os.environ.get("_X_AMZN_TRACE_ID") or hdrs.get("x-amzn-trace-id") or ""
    if "Root=" in xray:
        return xray.split("Root=", 1)[1].split(";", 1)[0][:64]
    rid = ((event.get("requestContext") or {}).get("requestId")) or getattr(ctx, "aws_request_id", "")
    return str(rid or f"SC-{uuid.uuid4().hex[:12].upper()}")[:64]


def _publish_appsync_edge(edge: dict) -> bool:
    endpoint = os.environ.get("APPSYNC_HTTP_ENDPOINT", "").strip()
    if not endpoint:
        return False
    try:
        sess = boto3.Session()
        creds = sess.get_credentials()
        if not creds:
            return False
        region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
        url = endpoint if endpoint.startswith("https://") else f"https://{endpoint}/event"
        if not url.endswith("/event"):
            url = url.rstrip("/") + "/event"
        payload = json.dumps({"channel": "/shagun/chain", "events": [json.dumps(edge)]})
        req = AWSRequest(method="POST", url=url, data=payload, headers={"Content-Type": "application/json"})
        SigV4Auth(creds.get_frozen_credentials(), "appsync", region).add_auth(req)
        r = urllib.request.Request(url, data=payload.encode(), headers=dict(req.headers), method="POST")
        with urllib.request.urlopen(r, timeout=3):
            return True
    except Exception as exc:
        print(f"[appsync] edge publish failed: {type(exc).__name__}: {exc}", flush=True)
        return False


def _put_spread_record(edge: dict) -> bool:
    stream = os.environ.get("SPREAD_STREAM", "").strip()
    if not stream:
        return False
    try:
        row = {
            "dt": edge["dt"],
            "session_token": edge["child_token"],
            "parent_token": edge["parent_token"],
            "verdict": edge["verdict"],
            "practice": bool(edge.get("practice", False)),
        }
        boto3.client("kinesis").put_record(
            StreamName=stream,
            Data=(json.dumps(row) + "\n").encode(),
            PartitionKey=edge["child_token"],
        )
        return True
    except Exception as exc:
        print(f"[kinesis] spread record failed: {type(exc).__name__}: {exc}", flush=True)
        return False


def handler(event, _ctx):
    method, path = event["httpMethod"], event["resource"]
    ref_id = _ref_id(event, _ctx)

    def send(code, body):
        if isinstance(body, dict) and "ref_id" not in body:
            body = {**body, "ref_id": ref_id}
        return reply(code, body, ref_id=ref_id)
    if method == "POST" and path == "/uploads":
        scan_id = uuid.uuid4().hex
        post = s3_client().generate_presigned_post(
            os.environ["BUCKET"],
            f"incoming/{scan_id}",
            Conditions=[["content-length-range", 1, MAX_BYTES]],
            ExpiresIn=300,
        )
        return send(201, {"scanId": scan_id, "upload": post})

    if method == "POST" and path == "/scans":
        try:
            body = _json_body(event)
            scan_id, name = str(body["scanId"]), str(body.get("name", ""))[:120]
            practice = bool(body.get("practice", False))
        except (ValueError, KeyError, TypeError, AttributeError):
            return send(400, {"error": "scanId is required"})
        if not ID.fullmatch(scan_id):
            return send(400, {"error": "bad scanId"})
        payload = {"scanId": scan_id, "key": f"incoming/{scan_id}", "name": name, "practice": practice, "ref_id": ref_id}
        queue_url = os.environ.get("QUEUE_URL")
        if queue_url:
            boto3.client("sqs").send_message(QueueUrl=queue_url, MessageBody=json.dumps(payload))
        else:
            sfn = boto3.client("stepfunctions")
            try:
                sfn.start_execution(stateMachineArn=os.environ["MACHINE"], name=scan_id, input=json.dumps(payload))
            except sfn.exceptions.ExecutionAlreadyExists:
                pass
        return send(202, {"scanId": scan_id, "practice": practice})

    if method == "POST" and path == "/scans/batch":
        try:
            body = _json_body(event)
            raw_items = list(body.get("items") or [])
        except (ValueError, TypeError, AttributeError):
            return send(400, {"error": "items list is required"})
        if not raw_items or len(raw_items) > 10:
            return send(400, {"error": "provide between 1 and 10 items"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        signers = load_signers(tbl)
        results_out = []
        to_dispatch = []
        for idx, entry in enumerate(raw_items):
            try:
                if not isinstance(entry, dict):
                    raise ValueError("item must be object")
                name = str(entry.get("name", f"file-{idx + 1}.apk"))[:120]
                sha = str(entry.get("sha256", "")).strip().lower()
                practice = bool(entry.get("practice", False)) or sha == PRACTICE_SHA256
                if sha and SHA256.fullmatch(sha):
                    if practice:
                        res = {"verdict": "danger_signs", "rules": ["SMS_ACCESS", "LURE_NAME_WITH_SMS", "PRACTICE_SIMULATION"], "score": 8, "rules_version": RULES_VERSION, "practice": True}
                        results_out.append({"scanId": sha[:32], "name": name, "status": "done", "skipped_upload": True, "practice": True, "result": res, "explanation": explain(res)})
                        continue
                    cached = tbl.get_item(Key={"pk": f"CACHE#{sha}#{RULES_VERSION}", "sk": "RESULT"}).get("Item")
                    if cached and "facts" in cached:
                        res = evaluate({**cached["facts"], "name": name}, signers=signers)
                        results_out.append({"scanId": sha[:32], "name": name, "status": "done", "skipped_upload": True, "cached": True, "result": res, "explanation": explain(res)})
                        continue
                scan_id = str(entry.get("scanId", ""))
                if not ID.fullmatch(scan_id):
                    raise ValueError("bad scanId")
                payload = {"scanId": scan_id, "key": f"incoming/{scan_id}", "name": name, "practice": practice, "ref_id": ref_id}
                to_dispatch.append(payload)
                results_out.append({"scanId": scan_id, "name": name, "status": "queued", "practice": practice})
            except Exception:
                bad_res = {"verdict": "could_not_check", "rules": []}
                results_out.append({"scanId": str(entry.get("scanId", "")) if isinstance(entry, dict) else "", "name": str(entry.get("name", f"file-{idx + 1}"))[:120] if isinstance(entry, dict) else f"file-{idx + 1}", "status": "done", "result": bad_res, "explanation": explain(bad_res)})
        if to_dispatch:
            batch_arn = os.environ.get("BATCH_MACHINE")
            if batch_arn:
                boto3.client("stepfunctions").start_execution(
                    stateMachineArn=batch_arn, name=f"batch-{uuid.uuid4().hex[:24]}", input=json.dumps({"items": to_dispatch})
                )
            elif os.environ.get("QUEUE_URL"):
                sqs_c = boto3.client("sqs")
                for p in to_dispatch:
                    sqs_c.send_message(QueueUrl=os.environ["QUEUE_URL"], MessageBody=json.dumps(p))
            elif os.environ.get("MACHINE"):
                sfn = boto3.client("stepfunctions")
                for p in to_dispatch:
                    sfn.start_execution(stateMachineArn=os.environ["MACHINE"], name=p["scanId"], input=json.dumps(p))
        return send(202, {"batchId": uuid.uuid4().hex[:16], "items": results_out})

    if method == "POST" and path == "/scans/lookup":
        try:
            body = _json_body(event)
            sha = str(body["sha256"]).strip().lower()
            name = str(body.get("name", ""))[:120]
            practice = bool(body.get("practice", False)) or sha == PRACTICE_SHA256
        except (ValueError, KeyError, TypeError, AttributeError):
            return send(400, {"error": "sha256 is required"})
        if not SHA256.fullmatch(sha):
            return send(400, {"error": "bad sha256"})
        if practice:
            res = {"verdict": "danger_signs", "rules": ["SMS_ACCESS", "LURE_NAME_WITH_SMS", "PRACTICE_SIMULATION"], "score": 8, "rules_version": RULES_VERSION, "practice": True}
            return send(
                200,
                {
                    "hit": True,
                    "skipped_upload": True,
                    "cached": False,
                    "practice": True,
                    "status": "done",
                    "scanId": sha[:32],
                    "result": res,
                    "explanation": explain(res),
                    "related": 0,
                    "links": [],
                },
            )
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        cached = tbl.get_item(Key={"pk": f"CACHE#{sha}#{RULES_VERSION}", "sk": "RESULT"}).get("Item")
        if not cached or "facts" not in cached:
            return send(200, {"hit": False})
        facts = {**cached["facts"], "name": name}
        signers = load_signers(tbl)
        result = evaluate(facts, signers=signers)
        ignore = {c.strip() for c in os.environ.get("IGNORE_CERTS", "").split(",") if c.strip()}
        related, links = collect_links(tbl, facts, ignore_certs=ignore)
        return send(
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
            return send(400, {"error": "bad scanId"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        item = tbl.get_item(Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"}).get("Item")
        if not item:
            item = tbl.get_item(Key={"pk": f"PRAC#{scan_id}", "sk": "RESULT"}).get("Item")
        if not item:
            return reply(200, {"status": "running"}, ref_id=ref_id)
        keys = ("status", "result", "explanation", "reworded", "related", "links", "guardduty_status", "cached", "practice", "ref_id")
        return send(200, {k: item[k] for k in keys if k in item})

    if method == "DELETE" and path == "/scans/{id}":
        scan_id = event["pathParameters"]["id"]
        if not ID.fullmatch(scan_id):
            return send(400, {"error": "bad scanId"})
        try:
            s3_client().delete_object(Bucket=os.environ["BUCKET"], Key=f"incoming/{scan_id}")
        except ClientError:
            pass
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        tbl.delete_item(Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"})
        tbl.delete_item(Key={"pk": f"PRAC#{scan_id}", "sk": "RESULT"})
        return reply(200, {"deleted": True, "scanId": scan_id}, ref_id=ref_id)

    if method == "POST" and path == "/reports/pdf":
        try:
            body = _json_body(event)
        except (ValueError, TypeError):
            return send(400, {"error": "valid json object is required"})
        scan_item = None
        scan_id = str(body.get("scanId", "")).strip()
        if scan_id:
            if not ID.fullmatch(scan_id):
                return send(400, {"error": "bad scanId"})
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
        return send(201, {"url": url, "key": key, "expiresIn": 900, "filename": "shagun-complaint-pack.pdf"})

    if method == "POST" and path == "/drafts/{id}/submit":
        if not _is_operator(event):
            return send(403, {"error": "operator authorization required"})
        did = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(did):
            return send(400, {"error": "bad draftId"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"DRAFT#{did}", "sk": "REPORT"}).get("Item")
        if not item:
            return send(404, {"error": "draft not found"})
        if item.get("approved"):
            return send(409, {"error": "already approved"})
        boto3.client("stepfunctions").start_execution(stateMachineArn=os.environ["APPROVAL_MACHINE"], input=json.dumps({"draftId": did}))
        return send(202, {"draftId": did, "status": "pending_approval"})

    if method == "POST" and path == "/drafts/{id}/approve":
        if not _is_operator(event):
            return send(403, {"error": "operator authorization required"})
        did = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(did):
            return send(400, {"error": "bad draftId"})
        try:
            body = _json_body(event)
            decision = str(body["decision"]).lower()
            reviewer = str(body.get("reviewer", "operator"))[:80]
        except (ValueError, KeyError, TypeError, AttributeError):
            return send(400, {"error": "decision is required"})
        if decision not in ("approve", "reject"):
            return send(400, {"error": "decision must be approve or reject"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"DRAFT#{did}", "sk": "REPORT"}).get("Item")
        if not item or not item.get("task_token"):
            return send(409, {"error": "draft is not awaiting human approval"})
        boto3.client("stepfunctions").send_task_success(
            taskToken=item["task_token"],
            output=json.dumps({"draftId": did, "decision": decision, "reviewer": reviewer}),
        )
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).put_item(
            Item={"pk": f"OP_AUDIT#{int(time.time())}#{did}", "sk": "LOG", "kind": "draft_approval", "target": did, "decision": decision, "reviewer": reviewer, "expires": int(time.time()) + 90 * 86400}
        )
        return send(200, {"draftId": did, "status": "ready" if decision == "approve" else "rejected"})

    if method == "GET" and path == "/rules/version":
        return send(200, get_runtime_rules_config())

    if method == "POST" and path == "/feedback":
        try:
            body = _json_body(event)
            helpful = bool(body["helpful"])
        except (ValueError, KeyError, TypeError, AttributeError):
            return send(400, {"error": "helpful boolean is required"})
        scan_id = str(body.get("scanId", ""))[:32]
        verdict = str(body.get("verdict", ""))[:32]
        note = redact_pii(str(body.get("note", ""))[:300]).strip()
        fid = uuid.uuid4().hex
        now = int(time.time())
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).put_item(
            Item={"pk": f"FEEDBACK#{fid}", "sk": "META", "feedbackId": fid, "scanId": scan_id, "verdict": verdict, "helpful": helpful, "note": note, "status": "queued", "created": now, "expires": now + 30 * 86400}
        )
        return send(201, {"feedbackId": fid, "status": "queued", "verdict_changed": False})

    if method == "GET" and path == "/feedback":
        if not _is_operator(event):
            return send(403, {"error": "operator authorization required"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        resp = tbl.scan(FilterExpression="begins_with(pk, :p)", ExpressionAttributeValues={":p": "FEEDBACK#"}, Limit=50)
        items = sorted(resp.get("Items", []), key=lambda x: int(x.get("created", 0)), reverse=True)
        return send(200, {"feedback": items[:25]})

    if method == "POST" and path == "/feedback/{id}/resolve":
        if not _is_operator(event):
            return send(403, {"error": "operator authorization required"})
        fid = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(fid):
            return send(400, {"error": "bad feedbackId"})
        try:
            body = _json_body(event)
            reviewer = str(body.get("reviewer", "operator"))[:80]
            action = str(body.get("action", "reviewed"))[:40]
        except (ValueError, TypeError, AttributeError):
            reviewer, action = "operator", "reviewed"
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        now = int(time.time())
        tbl.update_item(Key={"pk": f"FEEDBACK#{fid}", "sk": "META"}, UpdateExpression="SET #s = :s, reviewed_by = :r, reviewed_at = :t", ExpressionAttributeNames={"#s": "status"}, ExpressionAttributeValues={":s": action, ":r": reviewer, ":t": now})
        tbl.put_item(Item={"pk": f"OP_AUDIT#{now}#{fid}", "sk": "LOG", "kind": "feedback_resolve", "target": fid, "decision": action, "reviewer": reviewer, "expires": now + 90 * 86400})
        return send(200, {"feedbackId": fid, "status": action, "logged": True})

    if method == "POST" and path == "/checks/text":
        try:
            txt = str(_json_body(event)["text"]).strip()[:4000]
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "text is required"})
        if not txt:
            return send(400, {"error": "text is required"})
        return send(200, evaluate_text(txt))

    if method == "POST" and path == "/checks/link":
        try:
            url = str(_json_body(event)["url"]).strip()[:1000]
            return send(200, evaluate_url(url))
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "valid http/https url is required"})

    if method == "POST" and path == "/checks/upi":
        try:
            qr = str(_json_body(event)["qr"]).strip()[:1500]
            return send(200, explain_upi(qr))
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "valid upi:// QR string is required"})

    if method == "POST" and path == "/checks/screenshot":
        try:
            body = _json_body(event)
            raw_b64 = str(body["image_b64"]).strip()
            media = str(body.get("media_type", "image/png")).lower()
            if media not in ("image/png", "image/jpeg", "image/webp"):
                raise ValueError("unsupported image type")
            img_bytes = base64.b64decode(raw_b64, validate=True)
            if not img_bytes or len(img_bytes) > 3 * 1024 * 1024:
                raise ValueError("image size invalid")
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "valid base64 png/jpeg/webp image (<=3MB) is required"})
        fmt = media.split("/")[-1]
        kw = {
            "modelId": os.environ.get("VISION_MODEL_ID", "us.amazon.nova-lite-v1:0"),
            "messages": [{
                "role": "user",
                "content": [
                    {"image": {"format": fmt, "source": {"bytes": img_bytes}}},
                    {"text": "Transcribe only the visible text in this screenshot verbatim. Do not judge or add advice."},
                ],
            }],
            "inferenceConfig": {"maxTokens": 500, "temperature": 0.0},
        }
        if os.environ.get("GUARDRAIL_ID") and os.environ.get("GUARDRAIL_VERSION"):
            kw["guardrailConfig"] = {"guardrailIdentifier": os.environ["GUARDRAIL_ID"], "guardrailVersion": os.environ["GUARDRAIL_VERSION"]}
        if os.environ.get("AI_DEGRADE") == "1":
            return send(502, {"error": "screenshot AI temporarily degraded by cost guard; please paste message text manually"})
        try:
            resp = boto3.client("bedrock-runtime").converse(**kw)
            extracted = resp["output"]["message"]["content"][0]["text"].strip()
        except Exception:
            return send(502, {"error": "could not read screenshot right now; please paste message text manually"})
        return send(200, {"extracted_text": extracted, "requires_confirmation": True, "preview": evaluate_text(extracted)})

    if method == "POST" and path == "/checks/voice-intake":
        try:
            body = _json_body(event)
            clip = base64.b64decode(str(body["audio_b64"]).strip(), validate=True)
            if not clip or len(clip) > 5 * 1024 * 1024:
                raise ValueError("audio invalid")
            lang = "hi-IN" if body.get("lang") == "hi-IN" else "en-IN"
            fmt = str(body.get("format", "wav")).lower()
            if fmt not in ("wav", "webm", "mp3", "ogg", "mp4"):
                fmt = "webm"
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "valid base64 audio (<=5MB) is required"})
        job_id = f"shagun-{uuid.uuid4().hex[:16]}"
        key = f"incoming/{job_id}.{fmt}"
        try:
            s3_client().put_object(Bucket=os.environ["BUCKET"], Key=key, Body=clip)
            boto3.client("transcribe").start_transcription_job(
                TranscriptionJobName=job_id,
                LanguageCode=lang,
                MediaFormat=fmt,
                Media={"MediaFileUri": f"s3://{os.environ['BUCKET']}/{key}"},
            )
        except Exception as exc:
            print(f"[transcribe] start failed: {type(exc).__name__}: {exc}", flush=True)
            return send(502, {"error": "voice transcription unavailable right now; please type what happened"})
        return send(202, {"jobId": job_id, "status": "running"})

    if method == "GET" and path == "/checks/voice-intake/{id}":
        job_id = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not JOB_ID.fullmatch(job_id):
            return send(400, {"error": "bad jobId"})
        try:
            job = boto3.client("transcribe").get_transcription_job(TranscriptionJobName=job_id)["TranscriptionJob"]
        except Exception as exc:
            print(f"[transcribe] status failed: {type(exc).__name__}: {exc}", flush=True)
            return send(502, {"error": "transcription status unavailable; please type what happened"})
        st = job["TranscriptionJobStatus"]
        if st in ("QUEUED", "IN_PROGRESS"):
            return send(200, {"status": "running", "jobId": job_id})
        if st != "COMPLETED":
            return send(502, {"error": "transcription failed; please type what happened"})
        data = _fetch_transcript_json(job["Transcript"]["TranscriptFileUri"])
        txt = ((data.get("results") or {}).get("transcripts") or [{}])[0].get("transcript", "")
        return send(200, {"status": "done", "jobId": job_id, "transcript": txt, "requires_confirmation": True, "triage": voice_triage(txt)})

    if method == "POST" and path == "/checks/voice-triage":
        try:
            txt = str(_json_body(event)["transcript"]).strip()[:2000]
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "transcript is required"})
        return send(200, {"transcript": txt, "triage": voice_triage(txt)})

    if method == "POST" and path == "/translate":
        try:
            body = _json_body(event)
            txt = str(body["text"]).strip()[:1000]
            target = str(body["target_lang"]).strip().lower()
            if not txt or target not in TRANSLATE_LANGS:
                raise ValueError("bad input")
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "text and supported target_lang (mr,ta,te,bn,gu,hi,en) required"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        cache_pk = f"TR#{hashlib.sha256(txt.encode()).hexdigest()[:24]}#{target}"
        hit = tbl.get_item(Key={"pk": cache_pk, "sk": "TXT"}).get("Item")
        if hit and "translated" in hit:
            translated = hit["translated"]
        else:
            translated = boto3.client("translate").translate_text(
                Text=txt, SourceLanguageCode="en", TargetLanguageCode=target
            )["TranslatedText"]
            tbl.put_item(Item={"pk": cache_pk, "sk": "TXT", "translated": translated, "expires": int(time.time()) + 86400 * 30})
        return send(
            200,
            {
                "translated_text": translated,
                "target_lang": target,
                "machine_translated": target not in ("en", "hi"),
                "notice": "Machine translated — unreviewed; confirm key steps with a trusted person. / मशीनी अनुवाद — कृपया सत्यापित करें।",
            },
        )

    if method == "POST" and path == "/helper-links":
        try:
            body = _json_body(event)
            scan_id = str(body["scanId"]).strip()
            ttl = max(60, min(86400, int(body.get("ttl_seconds", 3600))))
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "valid scanId is required"})
        if not ID.fullmatch(scan_id):
            return send(400, {"error": "bad scanId"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        scan = tbl.get_item(Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"}).get("Item")
        if not scan or scan.get("status") != "done":
            return send(404, {"error": "completed scan not found"})
        raw_id = uuid.uuid4().hex
        tok = f"{raw_id}.{_helper_sig(raw_id)}"
        exp = int(time.time()) + ttl
        tbl.put_item(
            Item={
                "pk": f"HELPER#{tok}",
                "sk": "VIEW",
                "expires": exp,
                "result": scan["result"],
                "explanation": scan["explanation"],
                "links": scan.get("links", []),
            }
        )
        return send(201, {"token": tok, "expiresAt": exp})

    if method == "GET" and path == "/helper-links/{id}":
        tok = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not HELPER_TOK.fullmatch(tok):
            return send(400, {"error": "bad token"})
        raw_id, sig = tok.split(".", 1)
        if not hmac.compare_digest(sig, _helper_sig(raw_id)):
            return send(404, {"error": "invalid token"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"HELPER#{tok}", "sk": "VIEW"}).get("Item")
        if not item:
            return send(404, {"error": "helper link not found"})
        if int(item.get("expires", 0)) <= int(time.time()):
            return send(410, {"error": "helper link expired"})
        return send(200, {"result": item["result"], "explanation": item["explanation"], "links": item.get("links", [])})

    if method == "POST" and path == "/community-reports":
        try:
            body = _json_body(event)
            cat = str(body["category"]).strip()[:40]
            snip = redact_pii(str(body["text_snippet"]).strip()[:500])
            note = redact_pii(str(body.get("note", "")).strip()[:240])
            if not cat or not snip:
                raise ValueError("empty")
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "category and text_snippet are required"})
        rid = uuid.uuid4().hex
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).put_item(
            Item={
                "pk": "COMMUNITY#ALL",
                "sk": f"ITEM#{rid}",
                "reportId": rid,
                "category": cat,
                "text_snippet": snip,
                "note": note,
                "approved": False,
                "status": "hidden",
                "created": int(time.time()),
            }
        )
        return send(201, {"reportId": rid, "status": "hidden"})

    if method == "GET" and path == "/community-reports":
        rows = boto3.resource("dynamodb").Table(os.environ["TABLE"]).query(
            KeyConditionExpression="pk = :p",
            FilterExpression="approved = :t",
            ExpressionAttributeValues={":p": "COMMUNITY#ALL", ":t": True},
            Limit=100,
        ).get("Items", [])
        out = [{"reportId": r["reportId"], "category": r["category"], "text_snippet": r["text_snippet"], "note": r.get("note", "")} for r in rows]
        return send(200, {"reports": out})

    if method == "POST" and path == "/community-reports/{id}/moderate":
        if not _is_operator(event):
            return send(403, {"error": "operator authorization required"})
        rid = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(rid):
            return send(400, {"error": "bad reportId"})
        try:
            dec = str(_json_body(event)["decision"]).lower()
            if dec not in ("approve", "reject"):
                raise ValueError("bad")
        except (ValueError, KeyError, TypeError):
            return send(400, {"error": "decision must be approve or reject"})
        status = "published" if dec == "approve" else "rejected"
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).update_item(
            Key={"pk": "COMMUNITY#ALL", "sk": f"ITEM#{rid}"},
            UpdateExpression="SET approved = :a, #s = :st",
            ConditionExpression="attribute_exists(pk)",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":a": dec == "approve", ":st": status},
        )
        return send(200, {"reportId": rid, "status": status})

    if method == "GET" and path == "/trends":
        rows = boto3.resource("dynamodb").Table(os.environ["TABLE"]).query(
            KeyConditionExpression="pk = :p",
            ExpressionAttributeValues={":p": "TREND#ALL"},
        ).get("Items", [])
        verdicts = [
            {"verdict": r["sk"].removeprefix("VERDICT#"), "count": int(r["count"])}
            for r in rows
            if r["sk"].startswith("VERDICT#") and int(r.get("count", 0)) >= TREND_MIN_COUNT
        ]
        return send(200, {"min_count": TREND_MIN_COUNT, "verdicts": verdicts})

    if method == "POST" and path == "/voice":
        import html

        try:
            body = _json_body(event)
            text = str(body.get("text", "")).strip()[:600]
            lang = "hi-IN" if body.get("lang") == "hi" else "en-IN"
            digits = str(body.get("ssml_digits") or "").strip()
        except (ValueError, KeyError, TypeError, AttributeError):
            return send(400, {"error": "text or ssml_digits is required"})
        if digits and not re.fullmatch(r"[0-9]{3,15}", digits):
            return send(400, {"error": "ssml_digits must be 3 to 15 digits"})
        if not text and not digits:
            return send(400, {"error": "text is required"})
        if digits:
            msg_prefix = html.escape(text or ("मदद के लिए इस नंबर पर कॉल करें:" if lang == "hi-IN" else "Dial helpline number:"))
            speak_payload = f'<speak>{msg_prefix} <break time="250ms"/><say-as interpret-as="digits">{digits}</say-as></speak>'
            text_type = "ssml"
        else:
            speak_payload = text
            text_type = "text"
        audio = boto3.client("polly").synthesize_speech(
            VoiceId="Kajal", Engine="neural", LanguageCode=lang, OutputFormat="mp3",
            Text=speak_payload, TextType=text_type,
        )["AudioStream"].read()
        return send(200, {"audio_b64": base64.b64encode(audio).decode("ascii"), "contentType": "audio/mpeg", "ssml": bool(digits)})

    if method == "POST" and path == "/rescue-links":
        try:
            body = _json_body(event)
            verdict = str(body.get("verdict", "caution")).strip()
            practice = bool(body.get("practice", False))
            if verdict not in ("danger_signs", "caution", "none_found", "could_not_check"):
                verdict = "caution"
        except (ValueError, TypeError, AttributeError):
            return send(400, {"error": "valid json object is required"})
        raw_id = uuid.uuid4().hex
        tok = f"{raw_id}.{_helper_sig(raw_id)}"
        exp = int(time.time()) + 86400
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).put_item(
            Item={
                "pk": f"RESCUE#{raw_id}",
                "sk": "META",
                "used": False,
                "verdict": verdict,
                "practice": practice,
                "expires": exp,
                "ref_id": ref_id,
            }
        )
        return send(201, {"token": tok, "single_use": True, "expiresAt": exp, "practice": practice})

    if method == "GET" and path == "/rescue-links/{id}":
        tok = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not HELPER_TOK.fullmatch(tok):
            return send(400, {"error": "bad token"})
        raw_id, sig = tok.split(".", 1)
        if not hmac.compare_digest(sig, _helper_sig(raw_id)):
            return send(404, {"error": "invalid token"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        now = int(time.time())
        try:
            res = tbl.update_item(
                Key={"pk": f"RESCUE#{raw_id}", "sk": "META"},
                UpdateExpression="SET used = :t, used_at = :now",
                ConditionExpression="attribute_exists(pk) AND used = :f AND expires > :now",
                ExpressionAttributeValues={":t": True, ":f": False, ":now": now},
                ReturnValues="ALL_NEW",
            )["Attributes"]
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            cur = tbl.get_item(Key={"pk": f"RESCUE#{raw_id}", "sk": "META"}).get("Item")
            if not cur:
                return send(404, {"error": "rescue link not found"})
            if cur.get("used"):
                return send(
                    410,
                    {
                        "error": "already used",
                        "status": "already_used",
                        "message_en": "This single-use rescue link has already been used.",
                        "message_hi": "यह एक-बार उपयोग वाला बचाव लिंक पहले ही उपयोग हो चुका है।",
                    },
                )
            return send(410, {"error": "rescue link expired", "status": "expired"})
        return send(
            200,
            {
                "status": "ready",
                "single_use_consumed": True,
                "verdict": res.get("verdict", "caution"),
                "practice": bool(res.get("practice", False)),
                "headline_en": "Alert from someone checking a file forwarded by your phone",
                "advice_en": "Your phone may have forwarded a risky app without your knowledge. Call them to check; do not message inside WhatsApp or SMS.",
                "headline_hi": "मित्र चेतावनी: आपके फ़ोन से आगे भेजी गई फ़ाइल में जोखिम हो सकता है",
                "advice_hi": "हो सकता है आपके फ़ोन से आपकी जानकारी के बिना यह फ़ाइल भेजी गई हो। भेजने वाले को सीधे फ़ोन कॉल करें — मैसेज न भेजें।",
                "call_rule": "Call, do not message / सीधे कॉल करें, मैसेज न भेजें",
                "steps": [
                    "Open Settings -> Apps and remove unknown APKs immediately. / Settings -> Apps से अनजान APK तुरंत हटाएँ।",
                    "Call 1930 or file at cybercrime.gov.in if any money or OTP is at risk. / 1930 पर कॉल करें या cybercrime.gov.in पर रिपोर्ट करें।",
                ],
            },
        )

    if method == "POST" and path == "/chain/edge":
        try:
            body = _json_body(event)
            parent = body.get("parent_token")
            if parent is not None and str(parent).strip() != "":
                parent = str(parent).strip().lower()
                if not ANON_TOK.fullmatch(parent):
                    raise ValueError("bad parent_token")
            else:
                parent = "ROOT"
            verdict = str(body.get("verdict", "caution")).strip()
            if verdict not in ("danger_signs", "caution", "none_found", "could_not_check"):
                verdict = "caution"
            practice = bool(body.get("practice", False))
        except (ValueError, TypeError, AttributeError):
            return send(400, {"error": "anonymous 16-hex parent_token (or empty) required"})
        child = secrets.token_hex(8)
        dt = time.strftime("%Y-%m-%d", time.gmtime())
        pk = "PRAC_CHAIN" if practice else "CHAIN"
        edge = {
            "parent_token": parent,
            "child_token": child,
            "verdict": verdict,
            "dt": dt,
            "practice": practice,
        }
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).put_item(
            Item={
                "pk": pk,
                "sk": f"{int(time.time() * 1000):013d}#{child}",
                **edge,
                "expires": int(time.time()) + 86400 * 30,
            }
        )
        appsync_ok = _publish_appsync_edge(edge)
        spread_ok = _put_spread_record(edge)
        return send(201, {**edge, "appsync_published": appsync_ok, "spread_queued": spread_ok})

    if method == "GET" and path == "/chain":
        rows = boto3.resource("dynamodb").Table(os.environ["TABLE"]).query(
            KeyConditionExpression="pk = :p",
            ExpressionAttributeValues={":p": "CHAIN"},
            ScanIndexForward=False,
            Limit=40,
        ).get("Items", [])
        edges = [
            {"parent_token": r["parent_token"], "child_token": r["child_token"], "verdict": r.get("verdict", "caution"), "dt": r.get("dt", "")}
            for r in rows
        ]
        return send(200, {"edges": edges, "tokens_only": True})

    if method == "GET" and path == "/spread":
        rows = boto3.resource("dynamodb").Table(os.environ["TABLE"]).query(
            KeyConditionExpression="pk = :p",
            ExpressionAttributeValues={":p": "CHAIN"},
            Limit=500,
        ).get("Items", [])
        by_day: dict[str, set[str]] = {}
        for r in rows:
            if r.get("practice"):
                continue
            by_day.setdefault(r.get("dt", "unknown"), set()).add(r["child_token"])
        series = [
            {"dt": d, "sessions": len(toks)}
            for d, toks in sorted(by_day.items())
            if len(toks) >= TREND_MIN_COUNT
        ]
        suppressed = sum(1 for toks in by_day.values() if len(toks) < TREND_MIN_COUNT)
        return send(
            200,
            {
                "min_sessions": TREND_MIN_COUNT,
                "series": series,
                "suppressed_dates": suppressed,
                "saved_query": "ShagunSpreadCurve",
            },
        )

    return send(404, {"error": "not found"})
