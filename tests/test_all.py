import importlib.util, json, os, sys, zipfile, boto3, pytest
from pathlib import Path
from moto import mock_aws
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analyzer"), str(ROOT / "agent")]
import rules, explain, extract, handler, tools
spec = importlib.util.spec_from_file_location("api_handler", ROOT / "api/handler.py")
api = importlib.util.module_from_spec(spec); spec.loader.exec_module(api)
ispec = importlib.util.spec_from_file_location("ingest_handler", ROOT / "ingest/handler.py")
ingest = importlib.util.module_from_spec(ispec); ispec.loader.exec_module(ingest)
gspec = importlib.util.spec_from_file_location("gateway_lambda", ROOT / "agent/gateway_lambda.py")
gw_lambda = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gw_lambda)
SMS = ["android.permission.READ_SMS"]

def facts(**kw):
    return {**dict(sha256="a"*64, name="x.apk", package="p", permissions=[], accessibility_service=False,
        notification_listener=False, has_launcher=True, embedded_apk=False, telegram_bot=False, certs=[], hosts=[]), **kw}

def test_invite_asking_for_sms_is_flagged():
    assert rules.evaluate(facts(name="Wedding Invitation.apk", permissions=SMS))["verdict"] == "danger_signs"

def test_sms_plus_notification_listener_is_caution():
    r = rules.evaluate(facts(name="Bluetooth Helper.apk", permissions=SMS, notification_listener=True))
    assert r["verdict"] == "caution" and r["score"] == 5

def test_overlay_accessibility_install_and_staged_dropper_are_flagged():
    r1 = rules.evaluate(facts(accessibility_service=True,
                              permissions=["android.permission.SYSTEM_ALERT_WINDOW", "android.permission.REQUEST_INSTALL_PACKAGES"]))
    assert r1["verdict"] == "danger_signs"
    r2 = rules.evaluate(facts(embedded_apk=True, permissions=["android.permission.REQUEST_INSTALL_PACKAGES"]))
    assert r2["verdict"] == "danger_signs" and "STAGED_DROPPER" in r2["rules"]

def test_plain_app_is_never_called_safe():
    r = rules.evaluate(facts())
    assert r["verdict"] == "none_found" and "does not prove" in explain.explain(r)["en"]["headline"]

def test_every_rule_has_both_languages():
    assert {r[0] for r in rules.RULES} == set(explain.TEXT)
    assert set(explain.HEAD) == {"danger_signs", "caution", "none_found", "could_not_check"}

def test_non_apk_is_rejected(tmp_path):
    p = tmp_path / "x.apk"; p.write_bytes(b"hello")
    with pytest.raises(zipfile.BadZipFile):
        extract.extract(str(p), "x.apk")

@pytest.mark.skipif(not os.environ.get("BENIGN_APK"), reason="set BENIGN_APK to a harmless APK")
def test_extract_real_benign_apk():
    f = extract.extract(os.environ["BENIGN_APK"], "demo.apk")
    assert f["package"] and f["certs"]

@pytest.fixture
def aws(monkeypatch):
    for k, v in {"AWS_DEFAULT_REGION": "ap-south-1", "AWS_ACCESS_KEY_ID": "t", "AWS_SECRET_ACCESS_KEY": "t",
                 "TABLE": "t", "BUCKET": "bkt-shagun"}.items():
        monkeypatch.setenv(k, v)
    with mock_aws():
        boto3.client("dynamodb").create_table(TableName="t", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": a, "AttributeType": "S"} for a in ("pk", "sk")])
        role = boto3.client("iam").create_role(RoleName="r", AssumeRolePolicyDocument="{}")["Role"]["Arn"]
        arn = boto3.client("stepfunctions").create_state_machine(name="m", roleArn=role,
            definition=json.dumps({"StartAt": "a", "States": {"a": {"Type": "Succeed"}}}))["stateMachineArn"]
        monkeypatch.setenv("MACHINE", arn)
        yield

def call(method, resource, body=None, sid=None):
    r = api.handler({"httpMethod": method, "resource": resource, "body": body, "pathParameters": {"id": sid}}, None)
    return r["statusCode"], json.loads(r["body"])

def test_full_flow_and_linking(aws):
    code, up = call("POST", "/uploads"); assert code == 201
    sid = up["scanId"]
    body = json.dumps({"scanId": sid, "name": "Invite.apk"})
    assert call("POST", "/scans", body)[0] == 202
    assert call("POST", "/scans", body)[0] == 202  # retry is harmless
    assert call("GET", "/scans/{id}", sid=sid)[1] == {"status": "running"}
    for scan, sha in ((sid, "1"*64), ("b"*32, "2"*64)):
        f = facts(sha256=sha, certs=["c"*64], permissions=SMS, name="invite.apk")
        handler.finish({"scanId": scan, "facts": f, "result": rules.evaluate(f)}, None)
    assert call("GET", "/scans/{id}", sid="b"*32)[1]["related"] == 1
    assert sorted(tools.linked_samples("cert", "c"*64)) == ["1"*64, "2"*64]
    assert tools.save_draft_report("cert", "c"*64, "two samples share a signer")

def test_bad_input_and_failure_path(aws, monkeypatch):
    monkeypatch.setenv("ALLOW_ORIGIN", "https://d123.cloudfront.net")
    for bad in ("x", "[]", '{"scanId":"../etc"}', None):
        r = api.handler({"httpMethod": "POST", "resource": "/scans", "body": bad, "pathParameters": None}, None)
        assert r["statusCode"] == 400
        assert r["headers"]["Access-Control-Allow-Origin"] == "https://d123.cloudfront.net"
    handler.failed({"scanId": "d"*32}, None)
    assert call("GET", "/scans/{id}", sid="d"*32)[1]["result"]["verdict"] == "could_not_check"
    with pytest.raises(ValueError):
        tools.save_draft_report("host", "nothing.example", "no evidence")

def test_ingest_and_isolated_aes_sample_analyze(aws, monkeypatch, tmp_path):
    import io, pyzipper
    monkeypatch.setenv("SAMPLES_BUCKET", "bkt-samples")
    monkeypatch.setenv("MB_SECRET", "mb-secret")
    ingest._AUTH_KEY = None
    boto3.client("s3").create_bucket(Bucket="bkt-samples", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})
    boto3.client("secretsmanager").create_secret(Name="mb-secret", SecretString=json.dumps({"auth_key": "k-test"}))

    # Build a harmless AES-encrypted zip in memory (using BENIGN_APK if present, or minimal valid zip)
    apk_bytes = Path(os.environ["BENIGN_APK"]).read_bytes() if os.environ.get("BENIGN_APK") else b"not-an-apk"
    buf = io.BytesIO()
    with pyzipper.AESZipFile(buf, "w", compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as z:
        z.setpassword(b"infected")
        z.writestr("demo.apk", apk_bytes)
    zip_blob = buf.getvalue()

    class FakeResp:
        def __init__(self, b): self._b = b
        def read(self): return self._b
        def __enter__(self): return self
        def __exit__(self, *a): pass
    monkeypatch.setattr(ingest.urllib.request, "urlopen", lambda req, timeout=60: FakeResp(zip_blob))

    sha = "e" * 64
    r1 = ingest.handler({"sha256": sha}, None)
    assert r1["cached"] is False and r1["key"] == f"zips/{sha}.zip"
    assert ingest.handler({"sha256": sha}, None)["cached"] is True
    with pytest.raises(ValueError):
        ingest.handler({"sha256": "bad"}, None)

    if os.environ.get("BENIGN_APK"):
        res = handler.analyze({"mode": "sample_zip", "sha256": sha, "name": "demo.apk"}, None)
        assert res["facts"]["package"] and res["cached"] is False
        res2 = handler.analyze({"mode": "sample_zip", "sha256": sha, "name": "demo.apk"}, None)
        assert res2["cached"] is True

def test_ignore_certs_excludes_public_test_keys(aws, monkeypatch):
    testkey = "a40da80a59d170caa950cf15c18c454d47a39b26989d8b640ecd745ba71bf5dc"
    monkeypatch.setenv("IGNORE_CERTS", testkey)
    for scan, sha in (("e"*32, "3"*64), ("f"*32, "4"*64)):
        f = facts(sha256=sha, certs=[testkey], permissions=SMS, name="invite.apk")
        handler.finish({"scanId": scan, "facts": f, "result": rules.evaluate(f)}, None)
    assert call("GET", "/scans/{id}", sid="f"*32)[1]["related"] == 0
    assert tools.linked_samples("cert", testkey) == []

def test_guardduty_second_signal_and_timeout(aws):
    s3 = boto3.client("s3")
    s3.create_bucket(Bucket="bkt-shagun", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})

    # 1. THREATS_FOUND forces danger_signs even when static score is 0 or failed non-APK (e.g., EICAR)
    s3.put_object(Bucket="bkt-shagun", Key="incoming/eicar", Body=b"eicar")
    s3.put_object_tagging(Bucket="bkt-shagun", Key="incoming/eicar",
                          Tagging={"TagSet": [{"Key": "GuardDutyMalwareScanStatus", "Value": "THREATS_FOUND"}]})
    tag_ev = handler.check_tag({"scanId": "1"*32, "key": "incoming/eicar"}, None)
    assert tag_ev["gd_status"] == "THREATS_FOUND" and tag_ev["gd_ready"] is True
    handler.failed(tag_ev, None)
    res = call("GET", "/scans/{id}", sid="1"*32)[1]
    assert res["result"]["verdict"] == "danger_signs"
    assert "GUARDDUTY_THREATS_FOUND" in res["result"]["rules"]
    assert res["guardduty_status"] == "THREATS_FOUND"

    # 2. NO_THREATS_FOUND never lowers our verdict
    f_bad = facts(sha256="5"*64, name="Wedding Invitation.apk", permissions=SMS)
    r_bad = rules.evaluate(f_bad)
    handler.finish({"scanId": "2"*32, "key": "incoming/x", "facts": f_bad, "result": r_bad, "gd_status": "NO_THREATS_FOUND"}, None)
    assert call("GET", "/scans/{id}", sid="2"*32)[1]["result"]["verdict"] == "danger_signs"

    # 3. Timeout after 6 checks still returns our own verdict
    s3.put_object(Bucket="bkt-shagun", Key="incoming/pending", Body=b"x")
    ev = {"scanId": "3"*32, "key": "incoming/pending", "gd_checks": 5}
    out = handler.check_tag(ev, None)
    assert out["gd_status"] is None and out["gd_ready"] is True
    handler.finish({"scanId": "3"*32, "key": "incoming/pending", "facts": facts(sha256="6"*64),
                    "result": rules.evaluate(facts()), "gd_status": out["gd_status"]}, None)
    res3 = call("GET", "/scans/{id}", sid="3"*32)[1]
    assert res3["result"]["verdict"] == "none_found" and res3["guardduty_status"] == "TIMEOUT"

def test_voice_and_bedrock_guardrail_fallback(aws, monkeypatch):
    # Test /voice endpoint validation & Polly integration
    assert call("POST", "/voice", json.dumps({"text": ""}))[0] == 400
    class FakePolly:
        def synthesize_speech(self, **kw):
            assert kw["VoiceId"] == "Kajal" and kw["LanguageCode"] == "hi-IN"
            return {"AudioStream": type("S", (), {"read": lambda self: b"ID3demo"})()}
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: FakePolly() if svc == "polly" else boto3.client(svc, **kw))
    code, v = call("POST", "/voice", json.dumps({"text": "सावधान", "lang": "hi"}))
    assert code == 200 and v["contentType"] == "audio/mpeg" and v["audio_b64"]

    # Test Bedrock guardrail intervention falls back cleanly to fixed explanation without altering verdict
    monkeypatch.setenv("GUARDRAIL_ID", "gr-1")
    monkeypatch.setenv("GUARDRAIL_VERSION", "1")
    monkeypatch.setenv("REWORD_MODEL_ID", "us.amazon.nova-micro-v1:0")
    class FakeBr:
        def converse(self, **kw):
            return {"stopReason": "guardrail_intervened", "output": {"message": {"content": [{"text": "blocked"}]}}}
    orig_client = handler.boto3.client
    monkeypatch.setattr(handler.boto3, "client", lambda svc, **kw: FakeBr() if svc == "bedrock-runtime" else orig_client(svc, **kw))
    f_bad = facts(sha256="7"*64, name="Wedding Invitation.apk", permissions=SMS)
    handler.finish({"scanId": "4"*32, "key": "incoming/y", "facts": f_bad, "result": rules.evaluate(f_bad)}, None)
    r4 = call("GET", "/scans/{id}", sid="4"*32)[1]
    assert r4["result"]["verdict"] == "danger_signs" and "reworded" not in r4
    assert "Do not install" in r4["explanation"]["en"]["headline"]

def test_agent_gateway_lambda_dispatch(aws):
    class FakeCtx:
        def __init__(self, tool_name):
            self.client_context = type("C", (), {"custom": {"bedrockAgentCoreToolName": tool_name}})()
    for scan, sha in (("e"*32, "8"*64), ("f"*32, "9"*64)):
        f = facts(sha256=sha, hosts=["bad.example"], permissions=SMS, name="invite.apk")
        handler.finish({"scanId": scan, "facts": f, "result": rules.evaluate(f)}, None)
    out = gw_lambda.handler({"kind": "host", "value": "bad.example"}, FakeCtx("ShagunTools___linked_samples"))
    assert sorted(out["samples"]) == ["8"*64, "9"*64]
    draft = gw_lambda.handler({"kind": "host", "value": "bad.example", "summary": "2 linked"}, FakeCtx("ShagunTools___save_draft_report"))
    assert draft["draftId"]
    with pytest.raises(ValueError):
        gw_lambda.handler({}, FakeCtx("ShagunTools___send_takedown_email"))

def test_sha256_cache_and_sqs_buffer(aws, monkeypatch):
    # 1. SQS enqueue + sqs_worker starts Step Functions and isolates bad records
    q_url = boto3.client("sqs").create_queue(QueueName="q-scans")["QueueUrl"]
    monkeypatch.setenv("QUEUE_URL", q_url)
    code, up = call("POST", "/uploads")
    sid = up["scanId"]
    assert call("POST", "/scans", json.dumps({"scanId": sid, "name": "demo.apk"}))[0] == 202
    msgs = boto3.client("sqs").receive_message(QueueUrl=q_url, MaxNumberOfMessages=1)["Messages"]
    assert len(msgs) == 1
    batch = api.sqs_worker({"Records": [
        {"messageId": "ok-1", "body": msgs[0]["Body"]},
        {"messageId": "bad-1", "body": json.dumps({"scanId": "../bad"})},
    ]}, None)
    assert batch == {"batchItemFailures": [{"itemIdentifier": "bad-1"}]}

    # 2. Cached sha256 + RULES_VERSION skips androguard while re-evaluating lure file name
    f_benign = facts(sha256="c"*64, permissions=SMS, name="messages.apk")
    r_benign = rules.evaluate(f_benign)
    handler.finish({"scanId": sid, "key": f"incoming/{sid}", "facts": f_benign, "result": r_benign}, None)
    # Create dummy file matching sha256="c"*64? Actually verify analyze reads CACHE#<sha>#<RULES_VERSION>
    import hashlib
    s3 = boto3.client("s3")
    s3.create_bucket(Bucket="bkt-shagun", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})
    payload = b"dummy-apk-bytes"
    real_sha = hashlib.sha256(payload).hexdigest()
    f_real = facts(sha256=real_sha, permissions=SMS, name="messages.apk")
    handler.finish({"scanId": "1"*32, "key": "incoming/x", "facts": f_real, "result": rules.evaluate(f_real)}, None)
    s3.put_object(Bucket="bkt-shagun", Key="incoming/repeat", Body=payload)
    monkeypatch.setitem(sys.modules, "extract", type("E", (), {"extract": lambda *a: (_ for _ in ()).throw(AssertionError("should hit cache"))}))
    res_lure = handler.analyze({"scanId": "2"*32, "key": "incoming/repeat", "name": "Wedding Invitation.apk"}, None)
    assert res_lure["cached"] is True and res_lure["result"]["verdict"] == "danger_signs"
