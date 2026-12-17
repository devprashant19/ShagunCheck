import base64, json, os, re, uuid, boto3
from botocore.config import Config
ID = re.compile(r"[0-9a-f]{32}")
MAX_BYTES = 100 * 1024 * 1024

def s3_client():
    # regional endpoint, so browser uploads are not redirected (which breaks CORS)
    region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
    return boto3.client("s3", region_name=region, endpoint_url=f"https://s3.{region}.amazonaws.com",
                        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))

def reply(code, body):
    return {"statusCode": code,
            "headers": {"Access-Control-Allow-Origin": os.environ.get("ALLOW_ORIGIN", "*"),
                        "Content-Type": "application/json"},
            "body": json.dumps(body, default=int, ensure_ascii=False)}

def handler(event, _ctx):
    method, path = event["httpMethod"], event["resource"]
    if method == "POST" and path == "/uploads":
        scan_id = uuid.uuid4().hex
        post = s3_client().generate_presigned_post(os.environ["BUCKET"], f"incoming/{scan_id}",
            Conditions=[["content-length-range", 1, MAX_BYTES]], ExpiresIn=300)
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
    if method == "GET" and path == "/scans/{id}":
        scan_id = event["pathParameters"]["id"]
        if not ID.fullmatch(scan_id):
            return reply(400, {"error": "bad scanId"})
        item = boto3.resource("dynamodb").Table(os.environ["TABLE"]).get_item(Key={"pk": f"SCAN#{scan_id}", "sk": "RESULT"}).get("Item")
        if not item:
            return reply(200, {"status": "running"})
        return reply(200, {k: item[k] for k in ("status", "result", "explanation", "reworded", "related", "guardduty_status", "cached") if k in item})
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
