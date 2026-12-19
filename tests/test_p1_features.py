"""Unit and integration tests for P1 features (F29, F31, F32, F37, F38, F41, F43, F44, F49, F50, F51, F54)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analyzer"))
sys.path.insert(0, str(ROOT / "api"))

import explain  # noqa: E402
import official_signers  # noqa: E402
import rules  # noqa: E402


def test_f29_lookalike_package_typosquats_and_errors():
    """F29 flags typosquatted and homoglyph packages targeting official publishers while ignoring unrelated apps."""
    base = {
        "name": "update.apk",
        "permissions": ["android.permission.INTERNET"],
        "accessibility_service": False,
        "notification_listener": False,
        "has_launcher": True,
        "embedded_apk": False,
        "telegram_bot": False,
        "certs": ["deadbeef"],
    }
    for typo in ("com.mparivahn", "com.nic.rnparivahan", "com.digil0cker.android", "in.gov.maadhar.app"):
        res = rules.evaluate({**base, "package": typo})
        assert res["verdict"] == "danger_signs"
        assert "LOOKALIKE_PACKAGE" in res["rules"]
        exp = explain.explain(res)
        assert exp["en"]["reasons"] and exp["hi"]["reasons"]
        assert "safe" not in exp["en"]["headline"].lower()

    # Exact official package with matching cert is NOT flagged as lookalike
    real = rules.evaluate(
        {
            **base,
            "package": "com.nic.mparivahan",
            "certs": ["54208e16ee9d321f5485a4c256b4eba2d4044caad28255d25578b50c190bd9ab"],
        }
    )
    assert "LOOKALIKE_PACKAGE" not in real["rules"]
    assert real["official_signer_verified"] is True

    # Normal unrelated apps and empty/missing package names do not crash or false-alarm
    for benign in ("org.fossify.notes", "com.aurora.store", "", None, "singleword"):
        out = official_signers.detect_lookalike_package(benign)  # type: ignore[arg-type]
        assert out["lookalike_package"] is False


def test_f32_zip_archive_with_apk_and_password_zip(tmp_path, monkeypatch):
    """F32 flags a zip wrapping an APK via ZIP_WRAPPED_APK and handles password-locked zips cleanly."""
    import io
    import types
    import xml.etree.ElementTree as ET
    import zipfile

    import boto3
    import moto
    import pyzipper
    import extract  # noqa: E402
    import handler as az_handler  # noqa: E402

    # 1. Password-protected zip -> EncryptedArchiveError
    enc_path = tmp_path / "locked.zip"
    with pyzipper.AESZipFile(enc_path, "w", encryption=pyzipper.WZ_AES) as zf:
        zf.setpassword(b"secret123")
        zf.writestr("invite.apk", b"dummy")
    try:
        extract.extract(str(enc_path), "locked.zip")
        raise AssertionError("Expected EncryptedArchiveError")
    except extract.EncryptedArchiveError:
        pass

    # Verify failed() stores could_not_check + ENCRYPTED_ARCHIVE bilingual reason
    with moto.mock_aws():
        ddb = boto3.resource("dynamodb", region_name="ap-south-1")
        tbl = ddb.create_table(
            TableName="shagun-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        monkeypatch.setenv("TABLE", "shagun-test")
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
        az_handler.failed(
            {"scanId": "enc1", "error": {"Error": "EncryptedArchiveError", "Cause": "password-protected archive cannot be inspected"}},
            None,
        )
        saved = tbl.get_item(Key={"pk": "SCAN#enc1", "sk": "RESULT"})["Item"]
        assert saved["result"]["verdict"] == "could_not_check"
        assert "ENCRYPTED_ARCHIVE" in saved["result"]["rules"]
        assert "password-protected" in saved["explanation"]["en"]["reasons"][0].lower()
        assert "पासवर्ड" in saved["explanation"]["hi"]["reasons"][0]

    # 2. Regular zip containing an inner .apk -> wrapped_zip=True -> ZIP_WRAPPED_APK
    inner_buf = io.BytesIO()
    with zipfile.ZipFile(inner_buf, "w") as iz:
        iz.writestr("AndroidManifest.xml", b"stub-manifest")
        iz.writestr("classes.dex", b"stub-dex")
    outer_path = tmp_path / "invite_wrapper.zip"
    with zipfile.ZipFile(outer_path, "w") as oz:
        oz.writestr("WeddingCard/invite.apk", inner_buf.getvalue())

    class FakeAPK:
        def __init__(self, _p):
            pass

        def is_valid_APK(self):
            return True

        def get_android_manifest_xml(self):
            return ET.fromstring("<manifest></manifest>")

        def get_main_activity(self):
            return "MainActivity"

        def get_certificates_der_v3(self):
            return [b"cert1"]

        def get_certificates_der_v2(self):
            return []

        def get_permissions(self):
            return ["android.permission.INTERNET"]

        def get_package(self):
            return "com.invite.wrapper"

    fake_apk_mod = types.ModuleType("androguard.core.apk")
    fake_apk_mod.APK = FakeAPK  # type: ignore[attr-defined]
    fake_core_mod = types.ModuleType("androguard.core")
    fake_core_mod.apk = fake_apk_mod  # type: ignore[attr-defined]
    fake_ag_mod = types.ModuleType("androguard")
    fake_ag_mod.core = fake_core_mod  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "androguard", fake_ag_mod)
    monkeypatch.setitem(sys.modules, "androguard.core", fake_core_mod)
    monkeypatch.setitem(sys.modules, "androguard.core.apk", fake_apk_mod)

    facts = extract.extract(str(outer_path), "invite_wrapper.zip")
    assert facts["wrapped_zip"] is True
    evaluated = rules.evaluate(facts)
    assert "ZIP_WRAPPED_APK" in evaluated["rules"]
    assert evaluated["verdict"] == "caution"
    exp = explain.explain(evaluated)
    assert exp["en"]["reasons"] and exp["hi"]["reasons"]


def test_f31_batch_isolation_five_files_one_failure(monkeypatch):
    """F31 evaluates 5 batch items independently so one bad item never blocks the other 4."""
    import hashlib
    import importlib.util
    import json

    import boto3
    import moto

    spec = importlib.util.spec_from_file_location("api_handler_mod", ROOT / "api" / "handler.py")
    assert spec and spec.loader
    api_handler = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api_handler)

    with moto.mock_aws():
        ddb = boto3.resource("dynamodb", region_name="ap-south-1")
        tbl = ddb.create_table(
            TableName="shagun-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        sqs = boto3.client("sqs", region_name="ap-south-1")
        q_url = sqs.create_queue(QueueName="shagun-q")["QueueUrl"]
        cached_sha = "1" * 64
        tbl.put_item(
            Item={
                "pk": f"CACHE#{cached_sha}#{rules.RULES_VERSION}",
                "sk": "RESULT",
                "facts": {
                    "sha256": cached_sha,
                    "package": "com.example.benign",
                    "permissions": ["android.permission.INTERNET"],
                    "accessibility_service": False,
                    "notification_listener": False,
                    "has_launcher": True,
                    "embedded_apk": False,
                    "telegram_bot": False,
                    "certs": ["abc"],
                },
            }
        )
        monkeypatch.setenv("TABLE", "shagun-test")
        monkeypatch.setenv("QUEUE_URL", q_url)
        monkeypatch.delenv("BATCH_MACHINE", raising=False)
        monkeypatch.delenv("MACHINE", raising=False)
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")

        prac_sha = hashlib.sha256(b"SHAGUNCHECK-PRACTICE-DECOY-V1").hexdigest()
        ev = {
            "httpMethod": "POST",
            "resource": "/scans/batch",
            "headers": {},
            "body": json.dumps(
                {
                    "items": [
                        {"name": "cached.apk", "sha256": cached_sha},
                        {"name": "practice.apk", "sha256": prac_sha, "practice": True},
                        {"name": "corrupt-id.apk", "scanId": "NOT_VALID_HEX!"},
                        {"name": "queued1.apk", "scanId": "a" * 32},
                        {"name": "queued2.apk", "scanId": "b" * 32},
                    ]
                }
            ),
        }
        resp = api_handler.handler(ev, None)
        assert resp["statusCode"] == 202
        items = json.loads(resp["body"])["items"]
        assert len(items) == 5
        assert items[0]["status"] == "done" and items[0]["skipped_upload"] is True
        assert items[1]["status"] == "done" and items[1]["practice"] is True
        assert items[2]["status"] == "done" and items[2]["result"]["verdict"] == "could_not_check"
        assert items[3]["status"] == "queued" and items[4]["status"] == "queued"


def test_f54_polly_ssml_digit_by_digit_and_validation(monkeypatch):
    """F54 passes valid SSML digits to Polly using TextType='ssml' and rejects invalid digit input."""
    import importlib.util
    import json

    spec = importlib.util.spec_from_file_location("api_handler_ssml", ROOT / "api" / "handler.py")
    assert spec and spec.loader
    api_handler = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api_handler)

    seen = {}

    class FakeBody:
        def read(self):
            return b"ID3-fake-mp3"

    class FakePolly:
        def synthesize_speech(self, **kw):
            seen.update(kw)
            return {"AudioStream": FakeBody()}

    monkeypatch.setattr(api_handler.boto3, "client", lambda svc: FakePolly() if svc == "polly" else None)
    resp = api_handler.handler(
        {
            "httpMethod": "POST",
            "resource": "/voice",
            "headers": {},
            "body": json.dumps({"text": "Call helpline", "lang": "hi", "ssml_digits": "1930"}),
        },
        None,
    )
    assert resp["statusCode"] == 200
    assert json.loads(resp["body"])["ssml"] is True
    assert seen["TextType"] == "ssml"
    assert '<say-as interpret-as="digits">1930</say-as>' in seen["Text"]

    bad = api_handler.handler(
        {
            "httpMethod": "POST",
            "resource": "/voice",
            "headers": {},
            "body": json.dumps({"text": "Bad", "ssml_digits": "1930<script>"}),
        },
        None,
    )
    assert bad["statusCode"] == 400


def test_f41_f43_feedback_queue_iam_operator_and_audit_log(monkeypatch):
    """F41 queues feedback without altering verdicts; F43 restricts queue reads/resolves to IAM operators and logs audits."""
    import importlib.util
    import json

    import boto3
    import moto

    spec = importlib.util.spec_from_file_location("api_handler_fb", ROOT / "api" / "handler.py")
    assert spec and spec.loader
    api_handler = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api_handler)

    with moto.mock_aws():
        ddb = boto3.resource("dynamodb", region_name="ap-south-1")
        tbl = ddb.create_table(
            TableName="shagun-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        sid = "c" * 32
        tbl.put_item(Item={"pk": f"SCAN#{sid}", "sk": "RESULT", "status": "done", "result": {"verdict": "danger_signs"}})
        monkeypatch.setenv("TABLE", "shagun-test")
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")

        # 1. Public user submits negative feedback with phone PII -> queued, PII stripped, scan verdict NEVER changes
        post_resp = api_handler.handler(
            {
                "httpMethod": "POST",
                "resource": "/feedback",
                "headers": {},
                "body": json.dumps({"scanId": sid, "helpful": False, "verdict": "danger_signs", "note": "call +919876543210 wrong"}),
            },
            None,
        )
        assert post_resp["statusCode"] == 201
        fb_body = json.loads(post_resp["body"])
        assert fb_body["verdict_changed"] is False
        fid = fb_body["feedbackId"]
        assert tbl.get_item(Key={"pk": f"SCAN#{sid}", "sk": "RESULT"})["Item"]["result"]["verdict"] == "danger_signs"

        # 2. Unauthenticated GET /feedback or resolve -> 403
        unauth = api_handler.handler({"httpMethod": "GET", "resource": "/feedback", "headers": {}}, None)
        assert unauth["statusCode"] == 403

        # 3. IAM operator GET /feedback and POST /feedback/{id}/resolve -> 200 + OP_AUDIT# log written
        iam_ctx = {"identity": {"userArn": "arn:aws:iam::345243241455:role/Operator"}}
        op_list = api_handler.handler({"httpMethod": "GET", "resource": "/feedback", "headers": {}, "requestContext": iam_ctx}, None)
        assert op_list["statusCode"] == 200
        rows = json.loads(op_list["body"])["feedback"]
        assert len(rows) == 1 and "[REDACTED]" in rows[0]["note"]

        res_resp = api_handler.handler(
            {
                "httpMethod": "POST",
                "resource": "/feedback/{id}/resolve",
                "pathParameters": {"id": fid},
                "headers": {},
                "requestContext": iam_ctx,
                "body": json.dumps({"reviewer": "prashant", "action": "kept_verdict"}),
            },
            None,
        )
        assert res_resp["statusCode"] == 200 and json.loads(res_resp["body"])["logged"] is True
        audits = tbl.scan(FilterExpression="begins_with(pk, :p)", ExpressionAttributeValues={":p": "OP_AUDIT#"})["Items"]
        assert len(audits) == 1 and audits[0]["target"] == fid


def test_f44_appconfig_rules_load_and_rollback_fallback(monkeypatch):
    """F44 reads dynamic thresholds/version from AWS AppConfigData and falls back cleanly on rollback or error."""
    import io
    import json

    rules._APPCONFIG_CACHE.clear()
    monkeypatch.setenv("APPCONFIG_APP", "app1")
    monkeypatch.setenv("APPCONFIG_ENV", "live")
    monkeypatch.setenv("APPCONFIG_PROFILE", "prof1")

    class FakeAppConfigData:
        def __init__(self, payload: bytes | None, fail: bool = False):
            self.payload = payload
            self.fail = fail

        def start_configuration_session(self, **_kw):
            if self.fail:
                raise RuntimeError("appconfig unavailable")
            return {"InitialConfigurationToken": "tok-1"}

        def get_latest_configuration(self, **_kw):
            return {"Configuration": io.BytesIO(self.payload or b""), "NextPollConfigurationToken": "tok-2"}

    # 1. Deployed AppConfig config updates version label
    cfg_bytes = json.dumps({"rules_version": "2026.12-4", "caution_threshold": 3, "danger_threshold": 6}).encode()
    monkeypatch.setattr("boto3.client", lambda svc: FakeAppConfigData(cfg_bytes) if svc == "appconfigdata" else None)
    ev = rules.evaluate(
        {
            "name": "note.apk",
            "package": "com.example",
            "permissions": ["android.permission.INTERNET"],
            "accessibility_service": False,
            "notification_listener": False,
            "has_launcher": True,
            "embedded_apk": False,
            "telegram_bot": False,
            "certs": [],
        }
    )
    assert ev["rules_version"] == "2026.12-4" and ev["rules_source"] == "appconfig"

    # 2. On AppConfig failure / rollback error -> safely returns bundled RULES_VERSION fallback
    rules._APPCONFIG_CACHE.clear()
    monkeypatch.setattr("boto3.client", lambda svc: FakeAppConfigData(None, fail=True) if svc == "appconfigdata" else None)
    rb = rules.get_runtime_rules_config(force_refresh=True)
    assert rb["rules_version"] == rules.RULES_VERSION and rb["source"] == "bundled"
    rules._APPCONFIG_CACHE.clear()


def test_f49_fault_injection_always_returns_could_not_check(monkeypatch):
    """F49 guarantees forced analyzer failure routes to could_not_check and never none_found."""
    import boto3
    import moto
    import handler as az_handler  # noqa: E402

    monkeypatch.setenv("FORCE_FAULT", "1")
    try:
        try:
            az_handler.analyze({"scanId": "fault1", "key": "incoming/fault1", "name": "test.apk"}, None)
            raise AssertionError("Expected injected RuntimeError")
        except RuntimeError as exc:
            err_msg = str(exc)
    finally:
        monkeypatch.delenv("FORCE_FAULT", raising=False)

    with moto.mock_aws():
        ddb = boto3.resource("dynamodb", region_name="ap-south-1")
        tbl = ddb.create_table(
            TableName="shagun-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        monkeypatch.setenv("TABLE", "shagun-test")
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
        az_handler.failed({"scanId": "fault1", "error": {"Error": "RuntimeError", "Cause": err_msg}}, None)
        saved = tbl.get_item(Key={"pk": "SCAN#fault1", "sk": "RESULT"})["Item"]
        assert saved["result"]["verdict"] == "could_not_check"


def test_f50_retention_auditor_proof_and_stale_remediation(monkeypatch):
    """F50 proves compliant 0-stale receipt and remediates+alerts when an object exceeds 24h age."""
    import datetime
    import json

    import boto3
    import moto
    import retention  # noqa: E402

    with moto.mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(Bucket="u-bucket", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})
        s3.create_bucket(Bucket="t-bucket", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})
        sns = boto3.client("sns", region_name="ap-south-1")
        topic = sns.create_topic(Name="alerts")["TopicArn"]
        monkeypatch.setenv("UPLOADS_BUCKET", "u-bucket")
        monkeypatch.setenv("TRENDS_BUCKET", "t-bucket")
        monkeypatch.setenv("ALERTS_TOPIC", topic)
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")

        # 1. Fresh object (<24h) -> compliant: True, stale: 0
        s3.put_object(Bucket="u-bucket", Key="incoming/fresh1", Body=b"abc")
        res_clean = retention.handler({}, None)
        assert res_clean["compliant"] is True and res_clean["stale_objects_over_24h"] == 0

        # 2. Simulate >24h object by monkeypatching cutoff forward by 48h -> removed & audited
        orig_dt = datetime.datetime
        orig_td = datetime.timedelta

        class FutureDT(orig_dt):
            @classmethod
            def now(cls, tz=None):
                return orig_dt.now(tz) + orig_td(hours=48)

        monkeypatch.setattr(retention.datetime, "datetime", FutureDT)
        res_stale = retention.handler({}, None)
        assert res_stale["stale_objects_over_24h"] == 1 and res_stale["compliant"] is False
        assert "Contents" not in s3.list_objects_v2(Bucket="u-bucket", Prefix="incoming/")
        day = FutureDT.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        receipt = json.loads(s3.get_object(Bucket="t-bucket", Key=f"retention-audit/{day}.json")["Body"].read())
        assert receipt["remediated"] == 1
