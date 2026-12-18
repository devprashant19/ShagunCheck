import hashlib
import importlib.util
import json
import os
import sys
import zipfile
from pathlib import Path
import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analyzer"), str(ROOT / "agent")]
import extract, handler, rules, tools  # noqa: E402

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
            dex_hashes=[],
            repack_fingerprint="",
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
        "OPERATOR_KEY": "op-secret-123",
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
        app_arn = boto3.client("stepfunctions").create_state_machine(
            name="approval",
            roleArn=role,
            definition=json.dumps({"StartAt": "a", "States": {"a": {"Type": "Succeed"}}}),
        )["stateMachineArn"]
        monkeypatch.setenv("MACHINE", arn)
        monkeypatch.setenv("APPROVAL_MACHINE", app_arn)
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


def test_campaign_links_include_evidence_strength_and_repack_similarity(aws):
    # First dangerous sample with shared cert, host, dex, and repack_fingerprint
    for scan, sha in (("1" * 32, "1" * 64), ("2" * 32, "2" * 64)):
        f = facts(
            sha256=sha,
            certs=["c" * 64],
            hosts=["evil.example"],
            dex_hashes=["d" * 64],
            repack_fingerprint="r" * 64,
            permissions=SMS,
            name="Wedding Invitation.apk",
        )
        handler.finish({"scanId": scan, "facts": f, "result": rules.evaluate(f)}, None)

    code, res = call("GET", "/scans/{id}", sid="2" * 32)
    assert code == 200 and res["related"] == 1
    links = {l["kind"]: l for l in res["links"]}
    assert links["cert"]["strength"] == "strong" and links["cert"]["count"] == 1
    assert links["host"]["strength"] == "weak" and links["host"]["count"] == 1
    assert links["repack"]["strength"] == "medium" and links["repack"]["count"] == 1


def test_extract_computes_dex_and_repack_fingerprints():
    benign_apk = os.environ.get("BENIGN_APK") or "samples/benign/a2dp.Vol_169.apk"
    if not Path(benign_apk).exists():
        pytest.skip("local benign APK not present")
    f = extract.extract(benign_apk, "demo.apk")
    assert f["dex_hashes"] and all(len(h) == 64 for h in f["dex_hashes"])
    assert len(f["repack_fingerprint"]) == 64


def test_new_campaign_alert_emits_once_per_new_cluster(aws, monkeypatch):
    events_sent = []
    orig_client = handler.boto3.client

    class FakeEvents:
        def put_events(self, Entries):
            events_sent.extend(Entries)
            return {"FailedEntryCount": 0}

    monkeypatch.setattr(handler.boto3, "client", lambda svc, **kw: FakeEvents() if svc == "events" else orig_client(svc, **kw))
    monkeypatch.setenv("ALERT_BUS", "default")

    for i, sha in enumerate(("1" * 64, "2" * 64, "3" * 64)):
        f = facts(sha256=sha, certs=["f" * 64], permissions=SMS, name="Wedding Invitation.apk")
        handler.finish({"scanId": str(i) * 32, "facts": f, "result": rules.evaluate(f)}, None)

    # First sample creates cluster (size 1) -> no alert. Second hits >= 2 -> 1 alert. Third -> 0 duplicate alerts!
    assert len(events_sent) == 1
    assert events_sent[0]["DetailType"] == "NewCampaignDetected"
    detail = json.loads(events_sent[0]["Detail"])
    assert detail["kind"] == "cert" and detail["count"] >= 2


def test_draft_human_approval_requires_task_token_and_operator_key(aws, monkeypatch):
    for scan, sha in (("1" * 32, "1" * 64), ("2" * 32, "2" * 64)):
        f = facts(sha256=sha, certs=["c" * 64], permissions=SMS, name="Wedding Invitation.apk")
        handler.finish({"scanId": scan, "facts": f, "result": rules.evaluate(f)}, None)
    did = tools.save_draft_report("cert", "c" * 64, "two samples share cert")

    # Submitting without operator key -> 403
    assert call("POST", "/drafts/{id}/submit", sid=did)[0] == 403

    # Submit starts approval flow, Pause lambda writes task_token & status=pending_approval
    code, sub = call("POST", "/drafts/{id}/submit", sid=did, headers={"X-Operator-Key": "op-secret-123"})
    assert code == 202 and sub["status"] == "pending_approval"

    handler.pause_approval({"draftId": did, "taskToken": "tok-abc-123"}, None)

    # Approval without token cannot skip pause; approve with operator key fires Step Functions task token + finalize
    sfn_calls = []
    orig_client = api.boto3.client

    class FakeSfn:
        def send_task_success(self, taskToken, output):
            sfn_calls.append(("success", taskToken, json.loads(output)))

        def send_task_failure(self, taskToken, error="", cause=""):
            sfn_calls.append(("failure", taskToken, error))

    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: FakeSfn() if svc == "stepfunctions" else orig_client(svc, **kw))
    assert call("POST", "/drafts/{id}/approve", json.dumps({"decision": "approve"}), sid=did)[0] == 403
    code, out = call(
        "POST",
        "/drafts/{id}/approve",
        json.dumps({"decision": "approve", "reviewer": "analyst1"}),
        sid=did,
        headers={"X-Operator-Key": "op-secret-123"},
    )
    assert code == 200 and sfn_calls and sfn_calls[0][1] == "tok-abc-123"

    handler.finalize_approval({"draftId": did, "decision": "approve", "reviewer": "analyst1"}, None)
    item = boto3.resource("dynamodb").Table("t").get_item(Key={"pk": f"DRAFT#{did}", "sk": "REPORT"})["Item"]
    assert item["approved"] is True and item["status"] == "ready"


def test_public_accuracy_page_matches_results_csv():
    import csv

    acc_json = Path(ROOT / "web/public/results.json")
    acc_html = Path(ROOT / "web/public/accuracy.html")
    assert acc_json.exists() and acc_html.exists()
    data = json.loads(acc_json.read_text(encoding="utf-8"))
    rows = [r for r in csv.DictReader(open(ROOT / "results.csv", encoding="utf-8")) if r["set"] == "test"]
    spy_det = sum(r["label"] == "spyware" and r["verdict"] == "danger_signs" for r in rows)
    norm_fa = sum(r["label"] == "normal" and r["verdict"] == "danger_signs" for r in rows)
    assert data["test"]["spyware_detected"] == spy_det
    assert data["test"]["normal_false_alarms"] == norm_fa
    html = acc_html.read_text(encoding="utf-8").lower()
    assert "spynote" in html and "wedding scams" in html and "safe" not in html
