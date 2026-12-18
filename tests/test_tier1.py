import importlib.util
import json
import sys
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

SMS = ["android.permission.READ_SMS"]


def facts(**kw):
    return {
        **dict(
            sha256="a" * 64,
            name="x.apk",
            package="p",
            permissions=[],
            accessibility_service=False,
            notification_listener=False,
            has_launcher=True,
            embedded_apk=False,
            telegram_bot=False,
            certs=[],
            hosts=[],
        ),
        **kw,
    }


@pytest.fixture
def aws(monkeypatch):
    for k, v in {
        "AWS_DEFAULT_REGION": "us-east-1",
        "AWS_ACCESS_KEY_ID": "t",
        "AWS_SECRET_ACCESS_KEY": "t",
        "TABLE": "t",
        "BUCKET": "bkt-shagun",
        "ALLOW_ORIGIN": "https://d123.cloudfront.net",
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
        role = boto3.client("iam").create_role(RoleName="r", AssumeRolePolicyDocument="{}")["Role"]["Arn"]
        arn = boto3.client("stepfunctions").create_state_machine(
            name="m",
            roleArn=role,
            definition=json.dumps({"StartAt": "a", "States": {"a": {"Type": "Succeed"}}}),
        )["stateMachineArn"]
        monkeypatch.setenv("MACHINE", arn)
        yield


def call(method, resource, body=None, sid=None):
    r = api.handler({"httpMethod": method, "resource": resource, "body": body, "pathParameters": {"id": sid}}, None)
    return r["statusCode"], json.loads(r["body"])


def test_hash_first_lookup_skips_upload_and_rechecks_lure_name(aws):
    sha = "b" * 64
    code_miss, miss = call("POST", "/scans/lookup", json.dumps({"sha256": sha, "name": "demo.apk"}))
    assert code_miss == 200 and miss["hit"] is False

    f = facts(sha256=sha, permissions=SMS, name="messages.apk")
    handler.finish({"scanId": "1" * 32, "key": "incoming/x", "facts": f, "result": rules.evaluate(f)}, None)

    code_hit, hit = call("POST", "/scans/lookup", json.dumps({"sha256": sha, "name": "Wedding Invitation.apk"}))
    assert code_hit == 200
    assert hit["hit"] is True and hit["skipped_upload"] is True and hit["cached"] is True
    assert hit["result"]["verdict"] == "danger_signs"
    assert "LURE_NAME_WITH_SMS" in hit["result"]["rules"]

    assert call("POST", "/scans/lookup", json.dumps({"sha256": "short"}))[0] == 400


def test_official_signer_flags_fake_and_allows_verified_cert(aws):
    import official_signers  # noqa: E402

    nic_cert = "54208e16ee9d321f5485a4c256b4eba2d4044caad28255d25578b50c190bd9ab"
    assert official_signers.VERIFIED_SIGNERS["com.nic.mparivahan"]["certs"][0] == nic_cert
    assert "APKMirror" in official_signers.VERIFIED_SIGNERS["com.nic.mparivahan"]["source"]

    fake = facts(name="mParivahan Challan.apk", package="com.nic.mparivahan", certs=["f" * 64])
    res_fake = rules.evaluate(fake)
    assert res_fake["verdict"] == "danger_signs" and "FAKE_OFFICIAL_SIGNER" in res_fake["rules"]
    exp = explain.explain(res_fake)
    assert "hindi" not in exp["en"]["headline"].lower() and exp["hi"]["reasons"]

    real = facts(name="NextGen mParivahan.apk", package="com.nic.mparivahan", certs=[nic_cert])
    res_real = rules.evaluate(real)
    assert "FAKE_OFFICIAL_SIGNER" not in res_real["rules"]
    assert res_real.get("official_signer_verified") is True
    assert "safe" not in json.dumps(explain.explain(res_real)).lower()

    # DynamoDB signer record check
    boto3.resource("dynamodb").Table("t").put_item(
        Item={
            "pk": "SIGNER#org.demo.bank",
            "sk": "META",
            "package": "org.demo.bank",
            "aliases": ["demobank"],
            "certs": ["1" * 64],
            "publisher": "Demo Bank",
            "source": "verified test record",
        }
    )
    ddb_signers = official_signers.load_signers(boto3.resource("dynamodb").Table("t"))
    res_ddb = rules.evaluate(facts(name="DemoBank KYC.apk", package="org.demo.bank", certs=["2" * 64]), signers=ddb_signers)
    assert "FAKE_OFFICIAL_SIGNER" in res_ddb["rules"]


def test_complaint_pack_pdf_renders_hindi_and_expiring_link(aws):
    # Bad payload returns 400
    assert call("POST", "/reports/pdf", json.dumps({"scanId": "../bad"}))[0] == 400

    f = facts(sha256="c" * 64, permissions=SMS, name="Wedding Invitation.apk")
    handler.finish({"scanId": "2" * 32, "key": "incoming/x", "facts": f, "result": rules.evaluate(f)}, None)

    code, out = call(
        "POST",
        "/reports/pdf",
        json.dumps(
            {
                "scanId": "2" * 32,
                "complainant_name": "राजेश शर्मा",
                "bank_name": "State Bank of India",
                "utr": "435219876543",
                "amount": "15000",
                "incident_date": "2026-12-18",
                "notes": "शादी कार्ड APK आया था",
            }
        ),
    )
    assert code == 201
    assert out["expiresIn"] == 900
    assert out["key"].startswith("reports/") and out["key"].endswith(".pdf")
    assert "X-Amz-Signature" in out["url"]
    obj = boto3.client("s3").get_object(Bucket="bkt-shagun", Key=out["key"])["Body"].read()
    assert obj.startswith(b"%PDF-") and len(obj) > 2000
    # Personal details must NOT be stored permanently in DynamoDB
    items = boto3.resource("dynamodb").Table("t").scan()["Items"]
    assert all("435219876543" not in json.dumps(i, default=str) for i in items)


def test_delete_upload_now_removes_s3_and_scan_record(aws):
    assert call("DELETE", "/scans/{id}", sid="bad")[0] == 400
    sid = "3" * 32
    s3 = boto3.client("s3")
    s3.put_object(Bucket="bkt-shagun", Key=f"incoming/{sid}", Body=b"apk")
    f = facts(sha256="d" * 64, name="x.apk")
    handler.finish({"scanId": sid, "key": f"incoming/{sid}", "facts": f, "result": rules.evaluate(f)}, None)

    code, res = call("DELETE", "/scans/{id}", sid=sid)
    assert code == 200 and res == {"deleted": True, "scanId": sid}
    with pytest.raises(Exception):
        s3.head_object(Bucket="bkt-shagun", Key=f"incoming/{sid}")
    assert call("GET", "/scans/{id}", sid=sid)[1] == {"status": "running"}
