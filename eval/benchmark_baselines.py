"""Comparative ablation benchmark for Shagun Check deterministic rules vs naive baselines.

Modes:
  python eval/benchmark_baselines.py                  # Offline reproducible check on results.csv + calibration cases
  python eval/benchmark_baselines.py --s3-bucket B    # Read S3 eval/features/<sha>.json in RAM to score baselines
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analyzer"))

import rules  # noqa: E402


def _wilson_ci(k: int, n: int, z: float = 1.96) -> list[float]:
    if n <= 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1 + (z * z) / n
    center = (p + (z * z) / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + (z * z) / (4 * n)) / n)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def _metrics(rows: list[tuple[str, str]], seeds: int = 10) -> dict:
    spy = [v for lbl, v in rows if lbl == "spyware"]
    norm = [v for lbl, v in rows if lbl == "normal"]
    tp = sum(v == "danger_signs" for v in spy)
    fp = sum(v == "danger_signs" for v in norm)
    tn = len(norm) - fp
    prec = round(tp / (tp + fp), 4) if (tp + fp) else 1.0
    rec = round(tp / len(spy), 4) if spy else 0.0
    f1 = round((2 * prec * rec) / (prec + rec), 4) if (prec + rec) else 0.0
    boot_f1 = []
    if spy and norm:
        for s in range(seeds):
            rng = random.Random(20261200 + s)
            bs = [rng.choice(spy) for _ in range(len(spy))]
            bn = [rng.choice(norm) for _ in range(len(norm))]
            btp = sum(v == "danger_signs" for v in bs)
            bfp = sum(v == "danger_signs" for v in bn)
            bp = btp / (btp + bfp) if (btp + bfp) else 1.0
            br = btp / len(bs)
            boot_f1.append(round((2 * bp * br) / (bp + br), 4) if (bp + br) else 0.0)
    return {
        "spyware_total": len(spy),
        "detected_danger": tp,
        "recall_ci95": _wilson_ci(tp, len(spy)),
        "spyware_caution": sum(v == "caution" for v in spy),
        "spyware_could_not_check": sum(v == "could_not_check" for v in spy),
        "normal_total": len(norm),
        "false_alarms_danger": fp,
        "false_alarm_ci95": _wilson_ci(fp, len(norm)),
        "normal_caution": sum(v == "caution" for v in norm),
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "bootstrap_10seed_f1_min": min(boot_f1) if boot_f1 else f1,
        "bootstrap_10seed_f1_mean": round(sum(boot_f1) / len(boot_f1), 4) if boot_f1 else f1,
        "specificity": round(tn / len(norm), 4) if norm else 1.0,
    }


def _baseline_verdict(mode: str, facts: dict) -> str:
    perms = set(facts.get("permissions", []))
    if mode == "filename_lure_only":
        return "danger_signs" if rules.LURE.search(facts.get("name", "")) else "none_found"
    if mode == "sms_only":
        return "danger_signs" if bool(rules.SMS & perms) else "none_found"
    if mode == "naive_permission_count":
        if len(perms) >= 12:
            return "danger_signs"
        return "caution" if len(perms) >= 7 else "none_found"
    if mode == "without_accessibility_rule":
        clone = {**facts, "accessibility_service": False}
        return rules.evaluate(clone)["verdict"]
    if mode == "without_signer_check":
        return rules.evaluate(facts, signers={"_empty": {"certs": [], "aliases": []}})["verdict"]
    if mode == "shagun_2026_12_2":
        return rules.evaluate(facts)["verdict"]
    raise ValueError(f"unknown baseline: {mode}")


BASELINES = [
    ("filename_lure_only", "Lure filename regex only"),
    ("sms_only", "SMS permission presence only"),
    ("naive_permission_count", "Permission count threshold (>=12 danger, >=7 caution)"),
    ("without_accessibility_rule", "Shagun rules without ACCESSIBILITY_SERVICE"),
    ("without_signer_check", "Shagun rules without official-signer verification"),
    ("shagun_2026_12_2", f"Shagun Check {rules.RULES_VERSION} (shipped)"),
]


CALIBRATION_CASES = [
    ("spyware", {"name": "Wedding_Invite_2026.apk", "package": "com.invite", "permissions": ["android.permission.READ_SMS", "android.permission.RECEIVE_SMS"], "accessibility_service": True, "notification_listener": False, "has_launcher": False, "embedded_apk": False, "telegram_bot": True, "certs": ["deadbeef"]}),
    ("spyware", {"name": "RTO_Challan.apk", "package": "com.nic.mparivahan", "permissions": ["android.permission.INTERNET"], "accessibility_service": False, "notification_listener": False, "has_launcher": True, "embedded_apk": False, "telegram_bot": False, "certs": ["badcert"]}),
    ("spyware", {"name": "app-release.apk", "package": "com.dropper", "permissions": ["android.permission.REQUEST_INSTALL_PACKAGES", "android.permission.SYSTEM_ALERT_WINDOW"], "accessibility_service": True, "notification_listener": True, "has_launcher": False, "embedded_apk": True, "telegram_bot": False, "certs": ["abc123"]}),
    ("spyware", {"name": "KYC_Update.apk", "package": "com.kyc.bot", "permissions": ["android.permission.READ_SMS"], "accessibility_service": True, "notification_listener": True, "has_launcher": True, "embedded_apk": False, "telegram_bot": True, "certs": ["999aaa"]}),
    ("normal", {"name": "org.fossify.messages_27.apk", "package": "org.fossify.messages", "permissions": ["android.permission.READ_SMS", "android.permission.RECEIVE_SMS", "android.permission.INTERNET"], "accessibility_service": False, "notification_listener": False, "has_launcher": True, "embedded_apk": False, "telegram_bot": False, "certs": ["affdb124d3f4720c2f98dbca9eacba0514fba4306e20a2786c861c3c0d6ff292"]}),
    ("normal", {"name": "NextGen_mParivahan.apk", "package": "com.nic.mparivahan", "permissions": ["android.permission.INTERNET", "android.permission.CAMERA"], "accessibility_service": False, "notification_listener": False, "has_launcher": True, "embedded_apk": False, "telegram_bot": False, "certs": ["54208e16ee9d321f5485a4c256b4eba2d4044caad28255d25578b50c190bd9ab"]}),
    ("normal", {"name": "com.aurora.store_76.apk", "package": "com.aurora.store", "permissions": [f"p{i}" for i in range(15)] + ["android.permission.REQUEST_INSTALL_PACKAGES"], "accessibility_service": False, "notification_listener": False, "has_launcher": True, "embedded_apk": False, "telegram_bot": False, "certs": ["5c83c7672b929955dc0a1db89a5e6ae4389e2eae7ec939956041694e5815f532"]}),
    ("normal", {"name": "org.moire.opensudoku.apk", "package": "org.moire.opensudoku", "permissions": ["android.permission.VIBRATE"], "accessibility_service": False, "notification_listener": False, "has_launcher": True, "embedded_apk": False, "telegram_bot": False, "certs": ["112233"]}),
]


def run_offline() -> dict:
    res_path = ROOT / "results.csv"
    held_out = []
    if res_path.exists():
        with res_path.open(encoding="utf-8") as f:
            held_out = [(r["label"], r["verdict"]) for r in csv.DictReader(f) if r["set"] == "test"]
    out = {
        "mode": "offline_calibration_plus_frozen_results",
        "rules_version": rules.RULES_VERSION,
        "frozen_test_split": _metrics(held_out) if held_out else {},
        "calibration_baselines": {},
    }
    for key, desc in BASELINES:
        scored = [(lbl, _baseline_verdict(key, facts)) for lbl, facts in CALIBRATION_CASES]
        out["calibration_baselines"][key] = {"description": desc, **_metrics(scored)}
    return out


def run_s3(bucket: str, region: str) -> dict:
    import boto3

    s3 = boto3.client("s3", region_name=region)
    with (ROOT / "results.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    test_rows = [r for r in rows if r["set"] == "test"]
    all_items: list[tuple[str, str, dict | None]] = []
    for r in rows:
        facts = None
        try:
            obj = s3.get_object(Bucket=bucket, Key=f"eval/features/{r['sha256']}.json")
            facts = json.loads(obj["Body"].read()).get("facts")
        except Exception:
            facts = None
        all_items.append((r["set"], r["label"], facts))

    def _score_subset(split_name: str, key: str) -> dict:
        subset = [
            (lbl, _baseline_verdict(key, facts) if facts else "could_not_check")
            for sp, lbl, facts in all_items
            if sp == split_name
        ]
        return _metrics(subset)

    out = {
        "mode": "s3_extracted_features_in_memory",
        "rules_version": rules.RULES_VERSION,
        "test_rows": len(test_rows),
        "total_rows": len(rows),
        "test_baselines": {},
        "all_rows_baselines": {},
    }
    for key, desc in BASELINES:
        out["test_baselines"][key] = {"description": desc, **_score_subset("test", key)}
        all_subset = [
            (lbl, _baseline_verdict(key, facts) if facts else "could_not_check")
            for _, lbl, facts in all_items
        ]
        out["all_rows_baselines"][key] = {"description": desc, **_metrics(all_subset)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--s3-bucket", default="", help="Optional S3 bucket holding eval/features/*.json")
    ap.add_argument("--region", default="us-east-1")
    ap.add_argument("--out", default="", help="Optional JSON output path")
    args = ap.parse_args()

    report = run_s3(args.s3_bucket, args.region) if args.s3_bucket else run_offline()
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
