import base64
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.request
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
from scam_text import evaluate_text, evaluate_url, explain_upi, redact_pii, voice_triage
from sqs_worker import sqs_worker  # noqa: F401

ID = re.compile(r"[0-9a-f]{32}")
SHA256 = re.compile(r"[0-9a-f]{64}")
HELPER_TOK = re.compile(r"[0-9a-f]{32}\.[0-9a-f]{16}")
JOB_ID = re.compile(r"shagun-[0-9a-f]{16,32}")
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
            body = _json_body(event)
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
            try:
                sfn.start_execution(stateMachineArn=os.environ["MACHINE"], name=scan_id, input=json.dumps(payload))
            except sfn.exceptions.ExecutionAlreadyExists:
                pass
        return reply(202, {"scanId": scan_id})

    if method == "POST" and path == "/scans/lookup":
        try:
            body = _json_body(event)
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
            body = _json_body(event)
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
        boto3.client("stepfunctions").start_execution(stateMachineArn=os.environ["APPROVAL_MACHINE"], input=json.dumps({"draftId": did}))
        return reply(202, {"draftId": did, "status": "pending_approval"})

    if method == "POST" and path == "/drafts/{id}/approve":
        if not _is_operator(event):
            return reply(403, {"error": "operator authorization required"})
        did = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(did):
            return reply(400, {"error": "bad draftId"})
        try:
            body = _json_body(event)
            decision = str(body["decision"]).lower()
            reviewer = str(body.get("reviewer", "operator"))[:80]
        except (ValueError, KeyError, TypeError, AttributeError):
            return reply(400, {"error": "decision is required"})
        if decision not in ("approve", "reject"):
            return reply(400, {"error": "decision must be approve or reject"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"DRAFT#{did}", "sk": "REPORT"}).get("Item")
        if not item or not item.get("task_token"):
            return reply(409, {"error": "draft is not awaiting human approval"})
        boto3.client("stepfunctions").send_task_success(
            taskToken=item["task_token"],
            output=json.dumps({"draftId": did, "decision": decision, "reviewer": reviewer}),
        )
        return reply(200, {"draftId": did, "status": "ready" if decision == "approve" else "rejected"})

    if method == "POST" and path == "/checks/text":
        try:
            txt = str(_json_body(event)["text"]).strip()[:4000]
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "text is required"})
        if not txt:
            return reply(400, {"error": "text is required"})
        return reply(200, evaluate_text(txt))

    if method == "POST" and path == "/checks/link":
        try:
            url = str(_json_body(event)["url"]).strip()[:1000]
            return reply(200, evaluate_url(url))
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "valid http/https url is required"})

    if method == "POST" and path == "/checks/upi":
        try:
            qr = str(_json_body(event)["qr"]).strip()[:1500]
            return reply(200, explain_upi(qr))
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "valid upi:// QR string is required"})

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
            return reply(400, {"error": "valid base64 png/jpeg/webp image (<=3MB) is required"})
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
        try:
            resp = boto3.client("bedrock-runtime").converse(**kw)
            extracted = resp["output"]["message"]["content"][0]["text"].strip()
        except Exception:
            return reply(502, {"error": "could not read screenshot right now; please paste message text manually"})
        return reply(200, {"extracted_text": extracted, "requires_confirmation": True, "preview": evaluate_text(extracted)})

    if method == "POST" and path == "/checks/voice-intake":
        try:
            body = _json_body(event)
            clip = base64.b64decode(str(body["audio_b64"]).strip(), validate=True)
            if not clip or len(clip) > 5 * 1024 * 1024:
                raise ValueError("audio invalid")
            lang = "hi-IN" if body.get("lang") == "hi-IN" else "en-IN"
            fmt = str(body.get("format", "wav")).lower()
            if fmt not in ("wav", "webm", "mp3", "ogg"):
                fmt = "wav"
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "valid base64 audio (<=5MB) is required"})
        job_id = f"shagun-{uuid.uuid4().hex[:16]}"
        key = f"incoming/{job_id}.{fmt}"
        s3_client().put_object(Bucket=os.environ["BUCKET"], Key=key, Body=clip)
        boto3.client("transcribe").start_transcription_job(
            TranscriptionJobName=job_id,
            LanguageCode=lang,
            MediaFormat=fmt,
            Media={"MediaFileUri": f"s3://{os.environ['BUCKET']}/{key}"},
        )
        return reply(202, {"jobId": job_id, "status": "running"})

    if method == "GET" and path == "/checks/voice-intake/{id}":
        job_id = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not JOB_ID.fullmatch(job_id):
            return reply(400, {"error": "bad jobId"})
        job = boto3.client("transcribe").get_transcription_job(TranscriptionJobName=job_id)["TranscriptionJob"]
        st = job["TranscriptionJobStatus"]
        if st in ("QUEUED", "IN_PROGRESS"):
            return reply(200, {"status": "running", "jobId": job_id})
        if st != "COMPLETED":
            return reply(502, {"error": "transcription failed; please type what happened"})
        data = _fetch_transcript_json(job["Transcript"]["TranscriptFileUri"])
        txt = ((data.get("results") or {}).get("transcripts") or [{}])[0].get("transcript", "")
        return reply(200, {"status": "done", "jobId": job_id, "transcript": txt, "requires_confirmation": True, "triage": voice_triage(txt)})

    if method == "POST" and path == "/checks/voice-triage":
        try:
            txt = str(_json_body(event)["transcript"]).strip()[:2000]
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "transcript is required"})
        return reply(200, {"transcript": txt, "triage": voice_triage(txt)})

    if method == "POST" and path == "/translate":
        try:
            body = _json_body(event)
            txt = str(body["text"]).strip()[:1000]
            target = str(body["target_lang"]).strip().lower()
            if not txt or target not in TRANSLATE_LANGS:
                raise ValueError("bad input")
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "text and supported target_lang (mr,ta,te,bn,gu,hi,en) required"})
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
        return reply(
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
            return reply(400, {"error": "valid scanId is required"})
        if not ID.fullmatch(scan_id):
            return reply(400, {"error": "bad scanId"})
        tbl = boto3.resource("dynamodb").Table(os.environ["TABLE"])
        scan = tbl.get_item(Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"}).get("Item")
        if not scan or scan.get("status") != "done":
            return reply(404, {"error": "completed scan not found"})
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
        return reply(201, {"token": tok, "expiresAt": exp})

    if method == "GET" and path == "/helper-links/{id}":
        tok = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not HELPER_TOK.fullmatch(tok):
            return reply(400, {"error": "bad token"})
        raw_id, sig = tok.split(".", 1)
        if not hmac.compare_digest(sig, _helper_sig(raw_id)):
            return reply(404, {"error": "invalid token"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"HELPER#{tok}", "sk": "VIEW"}).get("Item")
        if not item:
            return reply(404, {"error": "helper link not found"})
        if int(item.get("expires", 0)) <= int(time.time()):
            return reply(410, {"error": "helper link expired"})
        return reply(200, {"result": item["result"], "explanation": item["explanation"], "links": item.get("links", [])})

    if method == "POST" and path == "/community-reports":
        try:
            body = _json_body(event)
            cat = str(body["category"]).strip()[:40]
            snip = redact_pii(str(body["text_snippet"]).strip()[:500])
            note = redact_pii(str(body.get("note", "")).strip()[:240])
            if not cat or not snip:
                raise ValueError("empty")
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "category and text_snippet are required"})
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
        return reply(201, {"reportId": rid, "status": "hidden"})

    if method == "GET" and path == "/community-reports":
        rows = boto3.resource("dynamodb").Table(os.environ["TABLE"]).query(
            KeyConditionExpression="pk = :p",
            FilterExpression="approved = :t",
            ExpressionAttributeValues={":p": "COMMUNITY#ALL", ":t": True},
            Limit=100,
        ).get("Items", [])
        out = [{"reportId": r["reportId"], "category": r["category"], "text_snippet": r["text_snippet"], "note": r.get("note", "")} for r in rows]
        return reply(200, {"reports": out})

    if method == "POST" and path == "/community-reports/{id}/moderate":
        if not _is_operator(event):
            return reply(403, {"error": "operator authorization required"})
        rid = str((event.get("pathParameters") or {}).get("id", "")).strip()
        if not ID.fullmatch(rid):
            return reply(400, {"error": "bad reportId"})
        try:
            dec = str(_json_body(event)["decision"]).lower()
            if dec not in ("approve", "reject"):
                raise ValueError("bad")
        except (ValueError, KeyError, TypeError):
            return reply(400, {"error": "decision must be approve or reject"})
        status = "published" if dec == "approve" else "rejected"
        boto3.resource("dynamodb").Table(os.environ["TABLE"]).update_item(
            Key={"pk": "COMMUNITY#ALL", "sk": f"ITEM#{rid}"},
            UpdateExpression="SET approved = :a, #s = :st",
            ConditionExpression="attribute_exists(pk)",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":a": dec == "approve", ":st": status},
        )
        return reply(200, {"reportId": rid, "status": status})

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
        return reply(200, {"min_count": TREND_MIN_COUNT, "verdicts": verdicts})

    if method == "POST" and path == "/voice":
        try:
            body = _json_body(event)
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
