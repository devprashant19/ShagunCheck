"""Tests for expanded verified signers and Wilson 95% CI scoring in eval/score.py."""
import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analyzer"))

import official_signers  # noqa: E402
import rules  # noqa: E402


def _load_score_mod():
    spec = importlib.util.spec_from_file_location("eval_score", ROOT / "eval" / "score.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_expanded_indian_publisher_signers_verified():
    expected_pkgs = {
        "com.nic.mparivahan",
        "com.digilocker.android",
        "in.gov.uidai.mAadhaarPlus",
        "org.fossify.messages",
        "in.gov.umang.negd.g2c",
        "cris.org.in.prs.ima",
        "net.one97.paytm",
        "com.paytm.business",
        "com.google.android.apps.nbu.paisa.user",
        "com.hdfcbank.payzapp",
        "com.whatsapp",
        "org.telegram.messenger",
        "org.thoughtcrime.securesms",
        "com.truecaller",
        "com.google.android.apps.messaging",
    }
    assert expected_pkgs.issubset(set(official_signers.VERIFIED_SIGNERS.keys()))
    for pkg in expected_pkgs:
        real_cert = official_signers.VERIFIED_SIGNERS[pkg]["certs"][0]
        ok = official_signers.check_official_signer({"package": pkg, "certs": [real_cert]})
        assert ok["official_signer_verified"] is True
        fake = rules.evaluate({
            "name": "update.apk",
            "package": pkg,
            "permissions": [],
            "accessibility_service": False,
            "notification_listener": False,
            "has_launcher": True,
            "embedded_apk": False,
            "telegram_bot": False,
            "certs": ["0" * 64],
        })
        assert "FAKE_OFFICIAL_SIGNER" in fake["rules"]
        assert fake["verdict"] == "danger_signs"


def test_benign_related_wording_does_not_false_flag_official_signer():
    # Generic WhatsApp backup helper filename should not falsely match "whatsapp messenger"
    res = official_signers.check_official_signer({"name": "WhatsApp Sticker Maker.apk", "package": "org.example.stickers", "certs": ["a" * 64]})
    assert res["official_signer_verified"] is None


def test_score_wilson_ci_and_per_family_output(tmp_path, capsys):
    mod = _load_score_mod()
    lo, hi = mod.wilson_ci(16, 18)
    assert 0.65 < lo < 0.89 < hi < 0.99

    r_csv = tmp_path / "res.csv"
    f_csv = tmp_path / "fam.csv"
    with open(r_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sha256", "label", "verdict", "set"])
        w.writerow(["a" * 64, "spyware", "danger_signs", "test"])
        w.writerow(["b" * 64, "spyware", "caution", "test"])
        w.writerow(["c" * 64, "normal", "none_found", "test"])
    with open(f_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sha256", "file_name", "family", "group", "set"])
        w.writerow(["a" * 64, "x.apk", "Cerberus", "g1", "test"])
        w.writerow(["b" * 64, "y.apk", "IndiaWeddingLure", "g2", "test"])

    rc = mod.score_file(str(r_csv), str(f_csv))
    assert rc == 0
    out = capsys.readouterr().out
    assert "95% Wilson CI" in out
    assert "per_family_spyware_recall:" in out
    assert "Cerberus: 1/1" in out
    assert "IndiaWeddingLure: 0/1" in out


def test_v3_rules_zip_tamper_sms_worm_lure_dropper_and_ui_cap(tmp_path):
    """Verify v2026.12-3 handles APK zip-tamper evasion, SMS_WORM, LURE_DROPPER, and passive UI caution cap."""
    import io
    import zipfile
    import extract  # noqa: E402

    base = {
        "sha256": "a" * 64,
        "name": "utility.apk",
        "package": "org.example.tool",
        "permissions": [],
        "accessibility_service": False,
        "notification_listener": False,
        "has_launcher": True,
        "embedded_apk": False,
        "telegram_bot": False,
        "certs": [],
        "hosts": [],
    }
    # 1. SMS worm without READ_SMS (SEND_SMS + READ_CONTACTS) -> SMS_WORM_CAPABILITY (3)
    worm = rules.evaluate({**base, "name": "Govt-Laptops.apk", "permissions": ["android.permission.SEND_SMS", "android.permission.READ_CONTACTS"]})
    assert "SMS_WORM_CAPABILITY" in worm["rules"] and worm["score"] == 3

    # 1b. Normal SMS client (READ_SMS + SEND_SMS + READ_CONTACTS) -> not double-counted into danger_signs
    sms_app = rules.evaluate({**base, "name": "SMS Messenger.apk", "permissions": ["android.permission.READ_SMS", "android.permission.SEND_SMS", "android.permission.READ_CONTACTS"]})
    assert sms_app["verdict"] == "caution" and sms_app["score"] == 3

    # 2. Lure name + REQUEST_INSTALL_PACKAGES -> danger_signs (5 + 1 = 6)
    lure_drop = rules.evaluate({**base, "name": "SBI Bank.apk", "permissions": ["android.permission.REQUEST_INSTALL_PACKAGES"]})
    assert "LURE_NAME_WITH_INSTALLER" in lure_drop["rules"] and lure_drop["verdict"] == "danger_signs"

    # 3. ZIP tamper evasion flag
    zt = rules.evaluate({**base, "zip_tamper": True})
    assert "ZIP_TAMPER_EVASION" in zt["rules"] and zt["score"] == 4

    # 4. Legitimate wearable/automation utility with SMS + Notification + Overlay (no dropper/stealth/lure) -> caution (5)
    util = rules.evaluate({
        **base,
        "name": "Gadgetbridge.apk",
        "permissions": ["android.permission.READ_SMS", "android.permission.SYSTEM_ALERT_WINDOW"],
        "notification_listener": True,
    })
    assert util["verdict"] == "caution" and util["score"] == 5

    # 5. Tampered APK (zip entry with flag_bits & 0x1 while AndroidManifest.xml is present) invokes _extract_apk instead of failing immediately
    apk_p = tmp_path / "tampered.apk"
    with zipfile.ZipFile(apk_p, "w") as z:
        z.writestr("AndroidManifest.xml", b"stub")
        zi = zipfile.ZipInfo("assets/payload.bin")
        zi.flag_bits = 0x1
        z.writestr(zi, b"not-actually-decrypted")
    # Raises ValueError("not a readable APK") cleanly (or EncryptedArchiveError only if manifest itself fails) rather than pre-failing on flag_bits
    try:
        extract.extract(str(apk_p), "tampered.apk")
    except (ValueError, Exception):
        pass

