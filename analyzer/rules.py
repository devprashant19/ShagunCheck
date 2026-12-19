"""Deterministic verdict. No model is involved. Never outputs "safe"."""
import json
import os
import re
import time
from official_signers import check_official_signer, detect_lookalike_package

RULES_VERSION = "2026.12-4"
_APPCONFIG_CACHE: dict[str, tuple[float, dict]] = {}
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
    ("ZIP_TAMPER_EVASION", 4, lambda f: bool(f.get("zip_tamper"))),
    ("TELEGRAM_BOT", 3, lambda f: f["telegram_bot"]),
    ("CAN_INSTALL_APPS", 1, lambda f: INSTALL in f["permissions"]),
    ("SCREEN_OVERLAY", 2, lambda f: OVERLAY in f["permissions"]),
    ("STAGED_DROPPER", 3, lambda f: f["embedded_apk"] and INSTALL in f["permissions"]),
    ("SMS_WORM_CAPABILITY", 3, lambda f: "android.permission.SEND_SMS" in f["permissions"] and ("android.permission.READ_CONTACTS" in f["permissions"] or "android.permission.READ_PHONE_STATE" in f["permissions"]) and not (SMS & set(f["permissions"]))),
    ("LURE_NAME_WITH_INSTALLER", 5, lambda f: bool(LURE.search(f.get("name", ""))) and INSTALL in f["permissions"]),
    ("FAKE_OFFICIAL_SIGNER", 6, lambda f: f.get("_official_signer_verified") is False),
    ("LOOKALIKE_PACKAGE", 6, lambda f: bool(f.get("_lookalike_target"))),
]
CAUTION_THRESHOLD = 3
THRESHOLD = 6


def get_runtime_rules_config(force_refresh: bool = False) -> dict:
    """Fetch active rules version and thresholds from AWS AppConfig, falling back safely to bundled constants."""
    fallback = {
        "rules_version": RULES_VERSION,
        "caution_threshold": CAUTION_THRESHOLD,
        "danger_threshold": THRESHOLD,
        "source": "bundled",
    }
    app = os.environ.get("APPCONFIG_APP", "")
    env = os.environ.get("APPCONFIG_ENV", "")
    prof = os.environ.get("APPCONFIG_PROFILE", "")
    if not (app and env and prof):
        return fallback
    cache_key = f"{app}:{env}:{prof}"
    now = time.time()
    if not force_refresh and cache_key in _APPCONFIG_CACHE and now - _APPCONFIG_CACHE[cache_key][0] < 60:
        return _APPCONFIG_CACHE[cache_key][1]
    try:
        import boto3

        client = boto3.client("appconfigdata")
        sess = client.start_configuration_session(
            ApplicationIdentifier=app,
            EnvironmentIdentifier=env,
            ConfigurationProfileIdentifier=prof,
        )
        cfg = client.get_latest_configuration(ConfigurationToken=sess["InitialConfigurationToken"])
        raw = cfg["Configuration"].read()
        if raw:
            parsed = json.loads(raw.decode("utf-8"))
            resolved = {
                "rules_version": str(parsed.get("rules_version") or RULES_VERSION)[:32],
                "caution_threshold": int(parsed.get("caution_threshold", CAUTION_THRESHOLD)),
                "danger_threshold": int(parsed.get("danger_threshold", THRESHOLD)),
                "source": "appconfig",
            }
            _APPCONFIG_CACHE[cache_key] = (now, resolved)
            return resolved
        elif cache_key in _APPCONFIG_CACHE:
            return _APPCONFIG_CACHE[cache_key][1]
        print(f"[appconfig] empty configuration for {app}/{env}/{prof}", flush=True)
    except Exception as exc:
        print(f"[appconfig] fallback triggered for {app}/{env}/{prof}: {type(exc).__name__}: {exc}", flush=True)
        return fallback
    return fallback


def evaluate(facts: dict, signers: dict | None = None) -> dict:
    cfg = get_runtime_rules_config()
    signer_info = check_official_signer(facts, signers=signers)
    lookalike_info = detect_lookalike_package(facts.get("package", ""), signers=signers)
    enriched = {
        **facts,
        "_official_signer_verified": signer_info["official_signer_verified"],
        "_lookalike_target": lookalike_info.get("lookalike_target"),
    }
    fired = [(i, p) for i, p, test in RULES if test(enriched)]
    fired_ids = {i for i, _ in fired}
    score = sum(p for _, p in fired)
    # Legitimate wearable/automation/spam-blocker apps commonly request Notification + Overlay together;
    # avoid double-counting that pair into danger_signs unless stealth, dropper, lure, C2, or dual SMS+Acc is present.
    elevating = {
        "NO_LAUNCHER_ICON",
        "EMBEDDED_APK",
        "ZIP_WRAPPED_APK",
        "ZIP_TAMPER_EVASION",
        "TELEGRAM_BOT",
        "CAN_INSTALL_APPS",
        "STAGED_DROPPER",
        "LURE_NAME_WITH_SMS",
        "LURE_NAME_WITH_INSTALLER",
        "SMS_WORM_CAPABILITY",
        "FAKE_OFFICIAL_SIGNER",
        "LOOKALIKE_PACKAGE",
    }
    if (
        {"NOTIFICATION_LISTENER", "SCREEN_OVERLAY"} <= fired_ids
        and not (fired_ids & elevating)
        and not ({"SMS_ACCESS", "ACCESSIBILITY_SERVICE"} <= fired_ids)
    ):
        score = max(0, score - 2)
    if score >= cfg["danger_threshold"]:
        verdict = "danger_signs"
    elif score >= cfg["caution_threshold"]:
        verdict = "caution"
    else:
        verdict = "none_found"
    out = {
        "verdict": verdict,
        "score": score,
        "rules": [i for i, _ in fired],
        "rules_version": cfg["rules_version"],
        "rules_source": cfg["source"],
    }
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
