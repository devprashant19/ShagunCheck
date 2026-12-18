import base64
import importlib.util
import json
import socket
import sys
import time
from pathlib import Path
import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analyzer"), str(ROOT / "agent")]
import rules, explain, handler  # noqa: E402

spec = importlib.util.spec_from_file_location("api_handler", ROOT / "api/handler.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


@pytest.fixture
def aws(monkeypatch):
    for k, v in {
        "AWS_DEFAULT_REGION": "us-east-1",
        "AWS_ACCESS_KEY_ID": "t",
        "AWS_SECRET_ACCESS_KEY": "t",
        "TABLE": "t",
        "BUCKET": "bkt-shagun",
        "TRENDS_BUCKET": "bkt-trends",
        "ALLOW_ORIGIN": "https://d123.cloudfront.net",
        "OPERATOR_KEY": "op-secret-123",
        "HELPER_SECRET": "helper-hmac-key",
    }.items():
        monkeypatch.setenv(k, v)
    with mock_aws():
        boto3.client("dynamodb").create_table(
            TableName="t",
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": a, "AttributeType": "S"} for a in ("pk", "sk")],
        )
        boto3.client("s3").create_bucket(Bucket="bkt-shagun")
        boto3.client("s3").create_bucket(Bucket="bkt-trends")
        yield


def call(method, resource, body=None, sid=None, headers=None):
    r = api.handler(
        {
            "httpMethod": method,
            "resource": resource,
            "body": body,
            "pathParameters": {"id": sid},
            "headers": headers or {},
        },
        None,
    )
    return r["statusCode"], json.loads(r["body"])


def test_scam_text_rules_written_examples(aws):
    import scam_text  # noqa: E402

    # Written synthetic examples (explicitly labelled in tests & results)
    examples = [
        ("CBI Digital Arrest: your parcel has drugs, stay on video call or arrest warrant", "DIGITAL_ARREST"),
        ("Dear consumer electricity power will be disconnected tonight 9pm update bill", "ELECTRICITY_CUTOFF"),
        ("Your SBI account KYC expired today update PAN link immediately", "KYC_FREEZE"),
        ("Congratulations KBC lottery winner claim prize by paying processing fee", "LOTTERY_SCAM"),
    ]
    for txt, expected_rule in examples:
        code, res = call("POST", "/checks/text", json.dumps({"text": txt}))
        assert code == 200
        assert res["result"]["verdict"] in ("danger_signs", "caution")
        assert expected_rule in res["result"]["rules"]
        assert res["explanation"]["hi"]["reasons"] and res["explanation"]["en"]["reasons"]
        assert "safe" not in json.dumps(res).lower()

    assert call("POST", "/checks/text", json.dumps({"text": ""}))[0] == 400


def test_url_text_only_makes_zero_outbound_network_calls(aws, monkeypatch):
    def no_network(*a, **kw):
        raise AssertionError("outbound network call forbidden in URL text check")

    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)

    code, bad = call("POST", "/checks/link", json.dumps({"url": "http://sbi-kyc-update.xn--p1ai/login/app.apk"}))
    assert code == 200 and bad["result"]["verdict"] == "danger_signs"
    assert "APK_DOWNLOAD_LINK" in bad["result"]["rules"] or "PUNYCODE_HOMOGRAPH" in bad["result"]["rules"]
    assert bad["network_requests"] == 0

    code_short, short = call("POST", "/checks/link", json.dumps({"url": "https://bit.ly/3demo"}))
    assert code_short == 200 and "SHORTENED_URL" in short["result"]["rules"]
    assert call("POST", "/checks/link", json.dumps({"url": "not-a-url"}))[0] == 400


def test_upi_qr_explainer_warns_pin_never_needed_to_receive(aws):
    uri = "upi://pay?pa=fraudster@ybl&pn=Lottery%20Claim&am=5000&cu=INR&tn=Refund%20Claim"
    code, res = call("POST", "/checks/upi", json.dumps({"qr": uri}))
    assert code == 200
    assert res["upi"]["payee_vpa"] == "fraudster@ybl"
    assert res["upi"]["amount"] == "5000"
    assert "never" in res["pin_warning"]["en"].lower() and "pin" in res["pin_warning"]["en"].lower()
    assert "पैसे लेने" in res["pin_warning"]["hi"]
    assert call("POST", "/checks/upi", json.dumps({"qr": "hello"}))[0] == 400


def test_screenshot_ocr_returns_text_for_user_confirmation_never_decides_verdict(aws, monkeypatch):
    class FakeBr:
        def converse(self, **kw):
            assert kw.get("guardrailConfig")
            return {"output": {"message": {"content": [{"text": "Your electricity power will be disconnected tonight. Call 9999."}]}}}

    orig = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: FakeBr() if svc == "bedrock-runtime" else orig(svc, **kw))
    monkeypatch.setenv("GUARDRAIL_ID", "gr-1")
    monkeypatch.setenv("GUARDRAIL_VERSION", "1")
    img_b64 = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode("ascii")
    code, out = call("POST", "/checks/screenshot", json.dumps({"image_b64": img_b64, "media_type": "image/png"}))
    assert code == 200
    assert out["requires_confirmation"] is True
    assert "electricity" in out["extracted_text"].lower()
    assert "ELECTRICITY_CUTOFF" in out["preview"]["result"]["rules"]


def test_voice_intake_transcribe_and_fixed_triage_tree(aws, monkeypatch):
    class FakeTranscribe:
        def start_transcription_job(self, **kw):
            return {"TranscriptionJob": {"TranscriptionJobName": kw["TranscriptionJobName"]}}

        def get_transcription_job(self, **kw):
            return {
                "TranscriptionJob": {
                    "TranscriptionJobStatus": "COMPLETED",
                    "Transcript": {"TranscriptFileUri": "https://s3.mock/transcript.json"},
                }
            }

    orig = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: FakeTranscribe() if svc == "transcribe" else orig(svc, **kw))
    monkeypatch.setattr(
        api,
        "_fetch_transcript_json",
        lambda uri: {"results": {"transcripts": [{"transcript": "I installed wedding APK and shared bank OTP"}]}},
    )

    clip = base64.b64encode(b"RIFFdemo").decode("ascii")
    code, start = call("POST", "/checks/voice-intake", json.dumps({"audio_b64": clip, "lang": "en-IN"}))
    assert code == 202 and start["jobId"]

    code2, poll = call("GET", "/checks/voice-intake/{id}", sid=start["jobId"])
    assert code2 == 200 and poll["status"] == "done" and poll["requires_confirmation"] is True
    assert "1930" in " ".join(poll["triage"]["steps_en"])


def test_translate_labels_machine_translated(aws, monkeypatch):
    class FakeTr:
        def translate_text(self, Text, SourceLanguageCode, TargetLanguageCode):
            return {"TranslatedText": f"[{TargetLanguageCode}] {Text}"}

    orig = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: FakeTr() if svc == "translate" else orig(svc, **kw))
    code, tr = call("POST", "/translate", json.dumps({"text": "Do not install this file.", "target_lang": "mr"}))
    assert code == 200 and tr["machine_translated"] is True
    assert "machine translated" in tr["notice"].lower()
    assert call("POST", "/translate", json.dumps({"text": "hi", "target_lang": "zz"}))[0] == 400


def test_helper_link_ttl_and_expiry(aws):
    f = dict(sha256="a" * 64, name="x.apk", package="p", permissions=["android.permission.READ_SMS"],
             accessibility_service=False, notification_listener=False, has_launcher=True,
             embedded_apk=False, telegram_bot=False, certs=[], hosts=[], dex_hashes=[], repack_fingerprint="")
    handler.finish({"scanId": "1" * 32, "facts": f, "result": rules.evaluate(f)}, None)

    code, created = call("POST", "/helper-links", json.dumps({"scanId": "1" * 32, "ttl_seconds": 600}))
    assert code == 201 and created["token"]
    tok = created["token"]

    c_ok, res = call("GET", "/helper-links/{id}", sid=tok)
    assert c_ok == 200 and res["result"]["verdict"] == "caution"

    # Simulate expiry -> must return 410 Gone
    boto3.resource("dynamodb").Table("t").update_item(
        Key={"pk": f"HELPER#{tok}", "sk": "VIEW"},
        UpdateExpression="SET expires = :e",
        ExpressionAttributeValues={":e": int(time.time()) - 10},
    )
    assert call("GET", "/helper-links/{id}", sid=tok)[0] == 410


def test_community_report_hidden_until_moderated(aws):
    code, cr = call(
        "POST",
        "/community-reports",
        json.dumps({"category": "wedding_apk", "text_snippet": "Call 9876543210 or pay bad@ybl", "note": "Fake card"}),
    )
    assert code == 201 and cr["status"] == "hidden"
    rid = cr["reportId"]

    # Public list shows 0 reports before moderation
    assert call("GET", "/community-reports")[1]["reports"] == []

    # Without operator auth -> 403
    assert call("POST", "/community-reports/{id}/moderate", json.dumps({"decision": "approve"}), sid=rid)[0] == 403

    # Operator approves -> visible and phone number was redacted
    c_mod, mod = call(
        "POST",
        "/community-reports/{id}/moderate",
        json.dumps({"decision": "approve"}),
        sid=rid,
        headers={"X-Operator-Key": "op-secret-123"},
    )
    assert c_mod == 200 and mod["status"] == "published"
    pub = call("GET", "/community-reports")[1]["reports"]
    assert len(pub) == 1 and "9876543210" not in pub[0]["text_snippet"]


def test_anonymous_trends_stream_suppresses_small_counts(aws):
    # Feed DynamoDB stream handler directly
    events = []
    for i in range(6):
        events.append({"eventName": "INSERT", "dynamodb": {"NewImage": {
            "pk": {"S": f"SCAN#{str(i)*32}"[:37]},
            "sk": {"S": "RESULT"},
            "result": {"M": {"verdict": {"S": "danger_signs"}, "rules": {"L": [{"S": "SMS_ACCESS"}]}}},
        }}})
    # Add only 2 caution scans (must be suppressed because count < 5)
    for i in range(6, 8):
        events.append({"eventName": "INSERT", "dynamodb": {"NewImage": {
            "pk": {"S": f"SCAN#{str(i)*32}"[:37]},
            "sk": {"S": "RESULT"},
            "result": {"M": {"verdict": {"S": "caution"}, "rules": {"L": []}}},
        }}})
    out = handler.trend_stream({"Records": events}, None)
    assert out["written"] == 8

    code, trends = call("GET", "/trends")
    assert code == 200 and trends["min_count"] == 5
    verdicts = {r["verdict"]: r["count"] for r in trends["verdicts"]}
    assert verdicts["danger_signs"] == 6
    assert "caution" not in verdicts


def test_pwa_manifest_and_offline_service_worker():
    sw = ROOT / "web/public/sw.js"
    mf = ROOT / "web/public/manifest.webmanifest"
    assert sw.exists() and mf.exists()
    sw_txt = sw.read_text(encoding="utf-8")
    mf_obj = json.loads(mf.read_text(encoding="utf-8"))
    assert "index.html" in sw_txt and "logo.svg" in sw_txt
    assert mf_obj["display"] == "standalone"
