import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analyzer"), str(ROOT / "agent")]
import handler as analyzer_handler  # noqa: E402

spec = importlib.util.spec_from_file_location("api_handler", ROOT / "api/handler.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def ev(method, resource, body=None, params=None):
    return {
        "httpMethod": method,
        "resource": resource,
        "body": json.dumps(body) if body is not None else None,
        "pathParameters": params or {},
    }


@pytest.fixture
def p0_aws(monkeypatch):
    for k, v in {
        "AWS_DEFAULT_REGION": "ap-south-1",
        "AWS_ACCESS_KEY_ID": "t",
        "AWS_SECRET_ACCESS_KEY": "t",
        "TABLE": "t-p0",
        "BUCKET": "bkt-p0",
        "TRENDS_BUCKET": "bkt-trends-p0",
        "ALLOW_ORIGIN": "https://d123.cloudfront.net",
    }.items():
        monkeypatch.setenv(k, v)
    with mock_aws():
        boto3.client("dynamodb").create_table(
            TableName="t-p0",
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": a, "AttributeType": "S"} for a in ("pk", "sk")],
        )
        boto3.client("s3").create_bucket(
            Bucket="bkt-p0",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        boto3.client("s3").create_bucket(
            Bucket="bkt-trends-p0",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        role = boto3.client("iam").create_role(RoleName="r-p0", AssumeRolePolicyDocument="{}")["Role"]["Arn"]
        arn = boto3.client("stepfunctions").create_state_machine(
            name="m-p0", definition='{"StartAt":"S","States":{"S":{"Type":"Pass","End":true}}}', roleArn=role
        )["stateMachineArn"]
        monkeypatch.setenv("MACHINE", arn)
        yield


def test_f42_reference_id_propagates(p0_aws, monkeypatch):
    monkeypatch.setenv("_X_AMZN_TRACE_ID", "Root=1-6762beef-0000111122223333;Parent=abc;Sampled=1")
    r = api.handler(ev("POST", "/checks/text", {"text": "Digital arrest CBI call"}), None)
    body = json.loads(r["body"])
    assert r["statusCode"] == 200
    assert body["ref_id"] == "1-6762beef-0000111122223333"
    assert "safe" not in r["body"].lower()


def test_t3_single_use_rescue_link_atomic(p0_aws):
    r_create = api.handler(ev("POST", "/rescue-links", {"verdict": "danger_signs", "practice": False}), None)
    assert r_create["statusCode"] == 201
    tok = json.loads(r_create["body"])["token"]

    r_first = api.handler(ev("GET", "/rescue-links/{id}", params={"id": tok}), None)
    d_first = json.loads(r_first["body"])
    assert r_first["statusCode"] == 200
    assert d_first["single_use_consumed"] is True
    assert "may" in d_first["advice_en"].lower()
    assert "call, do not message" in d_first["call_rule"].lower()
    assert "safe" not in r_first["body"].lower()

    r_second = api.handler(ev("GET", "/rescue-links/{id}", params={"id": tok}), None)
    assert r_second["statusCode"] == 410
    assert "already used" in r_second["body"].lower()

    r_bad = api.handler(ev("GET", "/rescue-links/{id}", params={"id": "bad"}), None)
    assert r_bad["statusCode"] == 400


def test_t4_t5_anonymous_chain_and_spread_threshold(p0_aws):
    # Rejects phone number or non-16-hex parent token
    bad = api.handler(ev("POST", "/chain/edge", {"parent_token": "+919876543210", "verdict": "caution"}), None)
    assert bad["statusCode"] == 400

    # Practice edge never leaks to GET /chain or GET /spread
    prac = api.handler(ev("POST", "/chain/edge", {"parent_token": None, "verdict": "danger_signs", "practice": True}), None)
    assert prac["statusCode"] == 201
    assert json.loads(api.handler(ev("GET", "/chain"), None)["body"])["edges"] == []

    # Create 4 real edges (< 5 threshold) -> spread suppresses them
    parent = None
    for _ in range(4):
        res = api.handler(ev("POST", "/chain/edge", {"parent_token": parent, "verdict": "danger_signs", "practice": False}), None)
        assert res["statusCode"] == 201
        parent = json.loads(res["body"])["child_token"]

    sp4 = json.loads(api.handler(ev("GET", "/spread"), None)["body"])
    assert sp4["series"] == []
    assert sp4["suppressed_dates"] == 1

    # 5th distinct session meets >= 5 threshold
    api.handler(ev("POST", "/chain/edge", {"parent_token": parent, "verdict": "danger_signs", "practice": False}), None)
    sp5 = json.loads(api.handler(ev("GET", "/spread"), None)["body"])
    assert len(sp5["series"]) == 1
    assert sp5["series"][0]["sessions"] == 5

    edges = json.loads(api.handler(ev("GET", "/chain"), None)["body"])["edges"]
    assert len(edges) == 5
    assert all(len(e["child_token"]) == 16 for e in edges)


def test_t8_practice_file_never_enters_trends_or_cache(p0_aws):
    decoy_sha = hashlib.sha256(b"SHAGUNCHECK-PRACTICE-DECOY-V1").hexdigest()
    lk = api.handler(ev("POST", "/scans/lookup", {"sha256": decoy_sha, "name": "practice-wedding-invite.apk", "practice": True}), None)
    d = json.loads(lk["body"])
    assert lk["statusCode"] == 200
    assert d["practice"] is True
    assert d["result"]["verdict"] == "danger_signs"
    assert "safe" not in lk["body"].lower()

    # Full S3 + analyzer upload path with practice=True stores PRAC# only, skipped by trend_stream
    up = json.loads(api.handler(ev("POST", "/uploads"), None)["body"])
    sid = up["scanId"]
    boto3.client("s3").put_object(Bucket="bkt-p0", Key=f"incoming/{sid}", Body=b"SHAGUNCHECK-PRACTICE-DECOY-V1")
    r_scan = api.handler(ev("POST", "/scans", {"scanId": sid, "name": "practice-wedding-invite.apk", "practice": True}), None)
    assert r_scan["statusCode"] == 202

    analyzed = analyzer_handler.analyze({"scanId": sid, "key": f"incoming/{sid}", "name": "practice-wedding-invite.apk", "practice": True, "ref_id": "1-prac-1"}, None)
    analyzer_handler.finish({**analyzed, "gd_status": "NO_THREATS_FOUND"}, None)

    tbl = boto3.resource("dynamodb").Table("t-p0")
    assert "Item" not in tbl.get_item(Key={"pk": f"SCAN#{sid}", "sk": "RESULT"})
    assert tbl.get_item(Key={"pk": f"PRAC#{sid}", "sk": "RESULT"})["Item"]["practice"] is True
    import rules  # noqa: E402
    assert "Item" not in tbl.get_item(Key={"pk": f"CACHE#{decoy_sha}#{rules.RULES_VERSION}", "sk": "RESULT"})

    # Confirm GET /scans/{id} serves PRAC# result cleanly
    got = json.loads(api.handler(ev("GET", "/scans/{id}", params={"id": sid}), None)["body"])
    assert got["status"] == "done" and got["practice"] is True and got["ref_id"] == "1-prac-1"

    # Simulate DynamoDB stream event for PRAC# -> trend_stream must write 0 rows
    stream_out = analyzer_handler.trend_stream({
        "Records": [{
            "eventName": "INSERT",
            "dynamodb": {"NewImage": {"pk": {"S": f"PRAC#{sid}"}, "practice": {"BOOL": True}, "result": {"M": {"verdict": {"S": "danger_signs"}, "rules": {"L": []}}}}},
        }]
    }, None)
    assert stream_out["written"] == 0
