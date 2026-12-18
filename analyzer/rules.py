"""Deterministic verdict. No model is involved. Never outputs "safe"."""
import re
from official_signers import check_official_signer, detect_lookalike_package

RULES_VERSION = "2026.12-2"
LURE = re.compile(r"(wedding|invit|shaadi|shadi|vivah|marriage|challan|parivah|parivh|rto|kisan|kyc|reward|courier|bill|sbl|sbi)", re.I)
SMS = {"android.permission.READ_SMS", "android.permission.RECEIVE_SMS"}
INSTALL = "android.permission.REQUEST_INSTALL_PACKAGES"
OVERLAY = "android.permission.SYSTEM_ALERT_WINDOW"

RULES = [  # id, points, test
    ("SMS_ACCESS", 3, lambda f: bool(SMS & set(f["permissions"]))),
    ("LURE_NAME_WITH_SMS", 3, lambda f: bool(LURE.search(f.get("name", ""))) and bool(SMS & set(f["permissions"]))),
    ("ACCESSIBILITY_SERVICE", 3, lambda f: f["accessibility_service"]),
    ("NOTIFICATION_LISTENER", 2, lambda f: f["notification_listener"]),
    ("NO_LAUNCHER_ICON", 2, lambda f: not f["has_launcher"]),
    ("EMBEDDED_APK", 2, lambda f: f["embedded_apk"]),
    ("ZIP_WRAPPED_APK", 3, lambda f: bool(f.get("wrapped_zip"))),
    ("TELEGRAM_BOT", 3, lambda f: f["telegram_bot"]),
    ("CAN_INSTALL_APPS", 1, lambda f: INSTALL in f["permissions"]),
    ("SCREEN_OVERLAY", 2, lambda f: OVERLAY in f["permissions"]),
    ("STAGED_DROPPER", 3, lambda f: f["embedded_apk"] and INSTALL in f["permissions"]),
    ("FAKE_OFFICIAL_SIGNER", 6, lambda f: f.get("_official_signer_verified") is False),
    ("LOOKALIKE_PACKAGE", 6, lambda f: bool(f.get("_lookalike_target"))),
]
CAUTION_THRESHOLD = 3
THRESHOLD = 6


def evaluate(facts: dict, signers: dict | None = None) -> dict:
    signer_info = check_official_signer(facts, signers=signers)
    lookalike_info = detect_lookalike_package(facts.get("package", ""), signers=signers)
    enriched = {
        **facts,
        "_official_signer_verified": signer_info["official_signer_verified"],
        "_lookalike_target": lookalike_info.get("lookalike_target"),
    }
    fired = [(i, p) for i, p, test in RULES if test(enriched)]
    score = sum(p for _, p in fired)
    if score >= THRESHOLD:
        verdict = "danger_signs"
    elif score >= CAUTION_THRESHOLD:
        verdict = "caution"
    else:
        verdict = "none_found"
    out = {"verdict": verdict, "score": score, "rules": [i for i, _ in fired], "rules_version": RULES_VERSION}
    if signer_info["official_signer_verified"] is not None:
        out["official_signer_verified"] = signer_info["official_signer_verified"]
        out["official_publisher"] = signer_info["matched_app"]
    if lookalike_info.get("lookalike_package"):
        out["lookalike_target"] = lookalike_info["lookalike_target"]
    return out


def merge_second_signal(result: dict, gd_status: str | None) -> dict:
    """Combine static verdict with GuardDuty Malware Protection for S3 tag."""
    merged = {**result, "rules": list(result.get("rules", []))}
    if gd_status == "THREATS_FOUND":
        merged["verdict"] = "danger_signs"
        if "GUARDDUTY_THREATS_FOUND" not in merged["rules"]:
            merged["rules"].append("GUARDDUTY_THREATS_FOUND")
    return merged
