"""10,000-scenario deterministic stress and latency invariant runner for Shagun Check."""
import json
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analyzer"))

import explain  # noqa: E402
import rules  # noqa: E402
import scam_text  # noqa: E402

SAFE_WORD = re.compile(r"\bsafe\b", re.I)

PERMS = [
    "android.permission.READ_SMS",
    "android.permission.RECEIVE_SMS",
    "android.permission.REQUEST_INSTALL_PACKAGES",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.INTERNET",
    "android.permission.CAMERA",
]
NAMES = ["Wedding_Invite_2026.apk", "RTO_Challan.apk", "PM_Kisan.apk", "notes.apk", "Fossify.apk", "shaadi_card.zip"]
PKGS = ["com.nic.mparivahan", "com.mparivahn", "com.digil0cker.android", "org.fossify.messages", "com.example.note"]
TEXTS = [
    "Digital arrest warrant CBI TRAI stay on Skype",
    "Electricity power cut bill update tonight +919876543210",
    "KYC expired update PAN immediately user@okaxis",
    "FedEx customs parcel held pay fee",
    "Lottery KBC prize winner claim OTP",
    "Namaste winter greetings",
]
URLS = [
    "http://sbi-kyc-update.top/app.apk",
    "https://xn--sbi-90a.com/login",
    "https://bit.ly/3xChallan",
    "http://192.168.1.50/kisan.apk",
    "https://cybercrime.gov.in",
]
UPIS = [
    "upi://pay?pa=helpdesk@okaxis&pn=RTO%20Challan&am=500",
    "upi://pay?pa=prize@paytm&pn=KBC%20Desk&am=4999",
    "upi://pay?pa=shop@okicici&pn=Kirana&am=120",
]


def run_stress(count: int = 10000, seed: int = 20261219) -> dict:
    rng = random.Random(seed)
    lat_us: list[float] = []
    verdicts = {"danger_signs": 0, "caution": 0, "none_found": 0}
    violations = 0
    t_all = time.perf_counter()

    for i in range(count):
        t0 = time.perf_counter()
        kind = i % 4
        if kind == 0:
            facts = {
                "name": rng.choice(NAMES),
                "package": rng.choice(PKGS),
                "permissions": [p for p in PERMS if rng.random() < 0.4],
                "accessibility_service": rng.random() < 0.3,
                "notification_listener": rng.random() < 0.25,
                "has_launcher": rng.random() < 0.75,
                "embedded_apk": rng.random() < 0.2,
                "wrapped_zip": rng.random() < 0.15,
                "telegram_bot": rng.random() < 0.2,
                "certs": ["54208e16ee9d321f5485a4c256b4eba2d4044caad28255d25578b50c190bd9ab"] if rng.random() < 0.2 else ["deadbeef"],
            }
            res = rules.evaluate(facts)
            exp = explain.explain(res)
            verdicts[res["verdict"]] += 1
            for lang in ("en", "hi"):
                if SAFE_WORD.search(exp[lang]["headline"]):
                    violations += 1
        elif kind == 1:
            msg = scam_text.redact_pii(rng.choice(TEXTS))
            out = scam_text.evaluate_text(msg)
            verdicts[out["result"]["verdict"]] += 1
            if "[REDACTED]" in msg and "+91" in msg:
                violations += 1
        elif kind == 2:
            out = scam_text.evaluate_url(rng.choice(URLS))
            verdicts[out["result"]["verdict"]] += 1
            if out["network_requests"] != 0:
                violations += 1
        else:
            out = scam_text.explain_upi(rng.choice(UPIS))
            if not out.get("upi", {}).get("payee_vpa"):
                violations += 1
        lat_us.append((time.perf_counter() - t0) * 1_000_000)

    total_s = time.perf_counter() - t_all
    lat_us.sort()
    n = len(lat_us)
    return {
        "scenarios": count,
        "seed": seed,
        "invariant_violations": violations,
        "verdicts_distribution": verdicts,
        "total_seconds": round(total_s, 4),
        "throughput_per_sec": round(count / total_s, 1),
        "latency_us": {
            "p50": round(lat_us[n // 2], 2),
            "p95": round(lat_us[int(n * 0.95)], 2),
            "p99": round(lat_us[int(n * 0.99)], 2),
        },
    }


def main():
    out = run_stress()
    out_path = ROOT / "docs" / "aws-evidence" / "stress10k.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    assert out["invariant_violations"] == 0


if __name__ == "__main__":
    main()
