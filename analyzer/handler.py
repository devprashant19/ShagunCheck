"""Lambda entry points. analyze runs in an isolated subnet with no internet route."""
import hashlib
import json
import os
import shutil
import tempfile
import time
import boto3
from botocore.exceptions import ClientError
from explain import explain
from links import STRENGTH, collect_links
from official_signers import load_signers
from rules import RULES_VERSION, evaluate, merge_second_signal


def table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE"])


def save(scan_id, pk_prefix="SCAN#", **item):
    table().put_item(Item={"pk": f"{pk_prefix}{scan_id}", "sk": "RESULT", "expires": int(time.time()) + 86400, **item})


def _analyze_sample_zip(event):
    import pyzipper
    from extract import MAX_UNPACKED, extract

    sha256 = str(event["sha256"]).lower()
    bucket = os.environ["SAMPLES_BUCKET"]
    s3 = boto3.client("s3")
    facts_key = f"facts/{sha256}.json"
    if not event.get("force"):
        try:
            obj = s3.get_object(Bucket=bucket, Key=facts_key)
            return {"sha256": sha256, "facts": json.loads(obj["Body"].read()), "cached": True}
        except s3.exceptions.NoSuchKey:
            pass
    zip_key = event.get("key") or f"zips/{sha256}.zip"
    pwd = os.environ.get("SAMPLE_ZIP_PASSWORD", "infected").encode()
    tmp_dir = "/tmp" if os.path.isdir("/tmp") else tempfile.gettempdir()
    with tempfile.TemporaryDirectory(dir=tmp_dir) as d:
        zf_path = os.path.join(d, "sample.zip")
        apk_path = os.path.join(d, "sample.apk")
        s3.download_file(bucket, zip_key, zf_path)
        with pyzipper.AESZipFile(zf_path) as z:
            z.setpassword(pwd)
            infos = [i for i in z.infolist() if not i.is_dir()]
            if not infos:
                raise ValueError("empty archive")
            apks = [i for i in infos if i.filename.lower().endswith(".apk")]
            entry = max(apks or infos, key=lambda i: i.file_size)
            if entry.file_size > MAX_UNPACKED:
                raise ValueError("archive entry too large to analyse")
            with z.open(entry) as src, open(apk_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
        facts = extract(apk_path, event.get("name", entry.filename))
    s3.put_object(Bucket=bucket, Key=facts_key, Body=json.dumps(facts).encode(), ServerSideEncryption="AES256")
    res = evaluate(facts)
    s3.put_object(Bucket=bucket, Key=f"eval/features/{sha256}.json",
                  Body=json.dumps({"facts": facts, "result": res}).encode(), ServerSideEncryption="AES256")
    return {"sha256": sha256, "facts": facts, "cached": False}


def analyze(event, _ctx):
    if event.get("mode") == "sample_zip":
        return _analyze_sample_zip(event)
    if os.environ.get("FORCE_FAULT") == "1" or event.get("force_fault"):
        raise RuntimeError("injected fault: forced analyzer failure")
    from extract import extract

    tmp_dir = "/tmp" if os.path.isdir("/tmp") else tempfile.gettempdir()
    name = event.get("name", "")
    practice = bool(event.get("practice"))
    ref_id = str(event.get("ref_id") or getattr(_ctx, "aws_request_id", ""))[:64]
    with tempfile.TemporaryDirectory(dir=tmp_dir) as d:
        apk_path = os.path.join(d, "upload.apk")
        boto3.client("s3").download_file(os.environ["BUCKET"], event["key"], apk_path)
        with open(apk_path, "rb") as fp:
            sha = hashlib.file_digest(fp, "sha256").hexdigest()
        if practice and sha == hashlib.sha256(b"SHAGUNCHECK-PRACTICE-DECOY-V1").hexdigest():
            facts = {"sha256": sha, "name": name or "practice-wedding-invite.apk", "certs": ["practice00000000"], "hosts": [], "practice": True}
            res = {"verdict": "danger_signs", "rules": ["SMS_ACCESS", "LURE_NAME_WITH_SMS", "PRACTICE_SIMULATION"], "score": 8, "rules_version": RULES_VERSION, "practice": True}
            return {"scanId": event["scanId"], "key": event["key"], "facts": facts, "result": res, "cached": False, "practice": True, "ref_id": ref_id}
        cached_item = None
        if not event.get("nocache") and not practice:
            try:
                cached_item = table().get_item(Key={"pk": f"CACHE#{sha}#{RULES_VERSION}", "sk": "RESULT"}).get("Item")
            except Exception:
                cached_item = None
        signers = load_signers(table())
        if cached_item and "facts" in cached_item:
            facts = {**cached_item["facts"], "name": name}
            return {"scanId": event["scanId"], "key": event["key"], "facts": facts,
                    "result": evaluate(facts, signers=signers), "cached": True, "practice": practice, "ref_id": ref_id}
        facts = extract(apk_path, name)
    return {"scanId": event["scanId"], "key": event["key"], "facts": facts, "result": evaluate(facts, signers=signers), "cached": False, "practice": practice, "ref_id": ref_id}


def _read_gd_tag(key: str | None) -> str | None:
    if not key or not os.environ.get("BUCKET"):
        return None
    try:
        tags = boto3.client("s3").get_object_tagging(Bucket=os.environ["BUCKET"], Key=key).get("TagSet", [])
        for t in tags:
            if t.get("Key") == "GuardDutyMalwareScanStatus":
                return t.get("Value")
    except Exception:
        return None
    return None


def check_tag(event, _ctx):
    """Poll GuardDutyMalwareScanStatus object tag in Step Functions."""
    checks = int(event.get("gd_checks", 0)) + 1
    gd_status = _read_gd_tag(event.get("key"))
    return {**event, "gd_status": gd_status, "gd_checks": checks, "gd_ready": bool(gd_status) or checks >= 6}


def _bedrock_reword(explanation: dict, verdict: str) -> dict | None:
    """Optional plain-language rewording behind Bedrock Guardrails. Fixed text is always the fallback."""
    gid = os.environ.get("GUARDRAIL_ID")
    gver = os.environ.get("GUARDRAIL_VERSION")
    mid = os.environ.get("REWORD_MODEL_ID")
    if not (gid and gver and mid) or verdict == "none_found":
        return None
    try:
        br = boto3.client("bedrock-runtime")
        prompt = (
            "Rewrite this warning in one short, calm sentence each in English and Hindi for an older relative. "
            "Do not use technical jargon. Keep the exact caution meaning. Return JSON with keys en and hi only.\n"
            f"English: {explanation['en']['headline']} {' '.join(explanation['en']['reasons'])}\n"
            f"Hindi: {explanation['hi']['headline']} {' '.join(explanation['hi']['reasons'])}"
        )
        resp = br.converse(
            modelId=mid,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            guardrailConfig={"guardrailIdentifier": gid, "guardrailVersion": gver},
            inferenceConfig={"maxTokens": 180, "temperature": 0.2},
        )
        if resp.get("stopReason") == "guardrail_intervened":
            return None
        txt = resp["output"]["message"]["content"][0]["text"].strip()
        s, e = txt.find("{"), txt.rfind("}")
        if s >= 0 and e > s:
            parsed = json.loads(txt[s : e + 1])
            if isinstance(parsed.get("en"), str) and isinstance(parsed.get("hi"), str):
                return {"en": parsed["en"][:280], "hi": parsed["hi"][:280]}
    except Exception:
        return None
    return None


def _emit_new_campaign_alert(tbl, kind: str, value: str, count: int):
    """Emit exactly one EventBridge alert when a cert/repack cluster reaches >= 2 distinct samples."""
    if not os.environ.get("ALERT_BUS") or kind not in ("cert", "repack") or count < 2:
        return
    pk = f"IND#{kind}#{value}"
    try:
        tbl.put_item(
            Item={"pk": f"ALERTED#{pk}", "sk": "SENT", "created": int(time.time()), "count": count},
            ConditionExpression="attribute_not_exists(pk)",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return
        raise
    boto3.client("events").put_events(
        Entries=[
            {
                "EventBusName": os.environ["ALERT_BUS"],
                "Source": "shaguncheck.analyzer",
                "DetailType": "NewCampaignDetected",
                "Detail": json.dumps({"kind": kind, "strength": STRENGTH[kind], "indicator_prefix": value[:16], "count": count}),
            }
        ]
    )


def finish(event, _ctx):
    """Link shared indicators, merge GuardDuty signal, emit new-campaign alerts, explain, store."""
    facts, scan_id = event["facts"], event["scanId"]
    practice = bool(event.get("practice") or facts.get("practice"))
    ref_id = str(event.get("ref_id") or getattr(_ctx, "aws_request_id", ""))[:64]
    gd_status = event.get("gd_status") or _read_gd_tag(event.get("key"))
    result = merge_second_signal(event["result"], gd_status)
    ignore = {c.strip() for c in os.environ.get("IGNORE_CERTS", "").split(",") if c.strip()}
    tbl = table()
    related, links = ([], []) if practice else collect_links(tbl, facts, ignore_certs=ignore)

    if result["verdict"] == "danger_signs" and not practice:
        to_index = [("cert", c) for c in facts.get("certs", []) if c not in ignore]
        to_index += [("host", h) for h in facts.get("hosts", [])]
        if facts.get("repack_fingerprint"):
            to_index.append(("repack", facts["repack_fingerprint"]))
        for dh in facts.get("dex_hashes", [])[:1]:
            to_index.append(("dex", dh))
        for kind, value in to_index:
            pk = f"IND#{kind}#{value}"
            tbl.put_item(Item={"pk": pk, "sk": facts["sha256"], "strength": STRENGTH.get(kind, "weak")})
            rows = tbl.query(KeyConditionExpression="pk = :p", ExpressionAttributeValues={":p": pk}, Limit=25)["Items"]
            if len({r["sk"] for r in rows}) >= 2:
                _emit_new_campaign_alert(tbl, kind, value, len({r["sk"] for r in rows}))

    explanation = explain(result)
    reworded = None if practice else _bedrock_reword(explanation, result["verdict"])
    extra = {"reworded": reworded} if reworded else {}
    save(
        scan_id,
        pk_prefix="PRAC#" if practice else "SCAN#",
        status="done",
        result=result,
        explanation=explanation,
        sha256=facts["sha256"],
        related=len(related),
        links=links,
        guardduty_status=gd_status or "TIMEOUT",
        cached=bool(event.get("cached", False)),
        practice=practice,
        ref_id=ref_id,
        **extra,
    )
    if not practice:
        cached_facts = {k: v for k, v in facts.items() if k != "name"}
        tbl.put_item(
            Item={
                "pk": f"CACHE#{facts['sha256']}#{result.get('rules_version', RULES_VERSION)}",
                "sk": "RESULT",
                "expires": int(time.time()) + 86400,
                "facts": cached_facts,
                "result": result,
            }
        )
    return {"scanId": scan_id, "practice": practice, "ref_id": ref_id}


def failed(event, _ctx):
    gd_status = event.get("gd_status") or _read_gd_tag(event.get("key"))
    practice = bool(event.get("practice"))
    ref_id = str(event.get("ref_id") or getattr(_ctx, "aws_request_id", ""))[:64]
    err = event.get("error") or {}
    err_text = f"{err.get('Error', '')} {err.get('Cause', '')}".lower()
    fail_rules = ["ENCRYPTED_ARCHIVE"] if ("encryptedarchiveerror" in err_text or "password-protected archive" in err_text) else []
    result = merge_second_signal({"verdict": "could_not_check", "rules": fail_rules}, gd_status)
    save(
        event["scanId"],
        pk_prefix="PRAC#" if practice else "SCAN#",
        status="done",
        result=result,
        explanation=explain(result),
        related=0,
        links=[],
        guardduty_status=gd_status or "TIMEOUT",
        practice=practice,
        ref_id=ref_id,
    )
    return {"scanId": event["scanId"], "practice": practice, "ref_id": ref_id}


def pause_approval(event, _ctx):
    """Store Step Functions task token on an unapproved draft report."""
    draft_id = str(event["draftId"]).strip()
    token = str(event["taskToken"])
    table().update_item(
        Key={"pk": f"DRAFT#{draft_id}", "sk": "REPORT"},
        UpdateExpression="SET #s = :pending, task_token = :tok, submitted_at = :now",
        ConditionExpression="attribute_exists(pk) AND approved = :f",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":pending": "pending_approval", ":tok": token, ":now": int(time.time()), ":f": False},
    )
    return {"draftId": draft_id, "status": "pending_approval"}


def finalize_approval(event, _ctx):
    """Transition DRAFT# to ready or rejected strictly after Step Functions task token completion."""
    draft_id = str(event["draftId"]).strip()
    decision = str(event.get("decision", "reject")).lower()
    approved = decision == "approve"
    status = "ready" if approved else "rejected"
    table().update_item(
        Key={"pk": f"DRAFT#{draft_id}", "sk": "REPORT"},
        UpdateExpression="SET approved = :a, #s = :st, reviewer = :rev, reviewed_at = :now REMOVE task_token",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={
            ":a": approved,
            ":st": status,
            ":rev": str(event.get("reviewer", "operator"))[:80],
            ":now": int(time.time()),
        },
    )
    return {"draftId": draft_id, "approved": approved, "status": status}


def trend_stream(event, _ctx):
    """Consume DynamoDB stream for SCAN# results and write anonymous aggregate events + S3 JSON."""
    tbl = table()
    s3 = boto3.client("s3")
    trends_bucket = os.environ.get("TRENDS_BUCKET")
    day = time.strftime("%Y-%m-%d", time.gmtime())
    written = 0
    for rec in event.get("Records", []):
        if rec.get("eventName") not in ("INSERT", "MODIFY"):
            continue
        img = (rec.get("dynamodb") or {}).get("NewImage") or {}
        pk = (img.get("pk") or {}).get("S", "")
        if not pk.startswith("SCAN#") or (img.get("practice") or {}).get("BOOL"):
            continue
        res = (img.get("result") or {}).get("M") or {}
        verdict = (res.get("verdict") or {}).get("S")
        if not verdict:
            continue
        rule_list = [r.get("S") for r in ((res.get("rules") or {}).get("L") or []) if r.get("S")]
        if trends_bucket:
            anon_id = hashlib.sha256(f"{pk}:{day}".encode()).hexdigest()[:16]
            row = {"dt": day, "verdict": verdict, "rules": rule_list}
            s3.put_object(
                Bucket=trends_bucket,
                Key=f"events/dt={day}/{anon_id}.json",
                Body=(json.dumps(row) + "\n").encode(),
                ContentType="application/json",
            )
        tbl.update_item(
            Key={"pk": "TREND#ALL", "sk": f"VERDICT#{verdict}"},
            UpdateExpression="ADD #c :one SET updated = :now",
            ExpressionAttributeNames={"#c": "count"},
            ExpressionAttributeValues={":one": 1, ":now": int(time.time())},
        )
        written += 1
    return {"written": written}
