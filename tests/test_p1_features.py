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
