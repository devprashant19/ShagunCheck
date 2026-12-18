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


def test_f32_zip_archive_with_apk_and_password_zip(tmp_path, monkeypatch):
    """F32 flags a zip wrapping an APK via ZIP_WRAPPED_APK and handles password-locked zips cleanly."""
    import io
    import types
    import xml.etree.ElementTree as ET
    import zipfile

    import boto3
    import moto
    import pyzipper
    import extract  # noqa: E402
    import handler as az_handler  # noqa: E402

    # 1. Password-protected zip -> EncryptedArchiveError
    enc_path = tmp_path / "locked.zip"
    with pyzipper.AESZipFile(enc_path, "w", encryption=pyzipper.WZ_AES) as zf:
        zf.setpassword(b"secret123")
        zf.writestr("invite.apk", b"dummy")
    try:
        extract.extract(str(enc_path), "locked.zip")
        raise AssertionError("Expected EncryptedArchiveError")
    except extract.EncryptedArchiveError:
        pass

    # Verify failed() stores could_not_check + ENCRYPTED_ARCHIVE bilingual reason
    with moto.mock_aws():
        ddb = boto3.resource("dynamodb", region_name="ap-south-1")
        tbl = ddb.create_table(
            TableName="shagun-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        monkeypatch.setenv("TABLE", "shagun-test")
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
        az_handler.failed(
            {"scanId": "enc1", "error": {"Error": "EncryptedArchiveError", "Cause": "password-protected archive cannot be inspected"}},
            None,
        )
        saved = tbl.get_item(Key={"pk": "SCAN#enc1", "sk": "RESULT"})["Item"]
        assert saved["result"]["verdict"] == "could_not_check"
        assert "ENCRYPTED_ARCHIVE" in saved["result"]["rules"]
        assert "password-protected" in saved["explanation"]["en"]["reasons"][0].lower()
        assert "पासवर्ड" in saved["explanation"]["hi"]["reasons"][0]

    # 2. Regular zip containing an inner .apk -> wrapped_zip=True -> ZIP_WRAPPED_APK
    inner_buf = io.BytesIO()
    with zipfile.ZipFile(inner_buf, "w") as iz:
        iz.writestr("AndroidManifest.xml", b"stub-manifest")
        iz.writestr("classes.dex", b"stub-dex")
    outer_path = tmp_path / "invite_wrapper.zip"
    with zipfile.ZipFile(outer_path, "w") as oz:
        oz.writestr("WeddingCard/invite.apk", inner_buf.getvalue())

    class FakeAPK:
        def __init__(self, _p):
            pass

        def is_valid_APK(self):
            return True

        def get_android_manifest_xml(self):
            return ET.fromstring("<manifest></manifest>")

        def get_main_activity(self):
            return "MainActivity"

        def get_certificates_der_v3(self):
            return [b"cert1"]

        def get_certificates_der_v2(self):
            return []

        def get_permissions(self):
            return ["android.permission.INTERNET"]

        def get_package(self):
            return "com.invite.wrapper"

    fake_apk_mod = types.ModuleType("androguard.core.apk")
    fake_apk_mod.APK = FakeAPK  # type: ignore[attr-defined]
    fake_core_mod = types.ModuleType("androguard.core")
    fake_core_mod.apk = fake_apk_mod  # type: ignore[attr-defined]
    fake_ag_mod = types.ModuleType("androguard")
    fake_ag_mod.core = fake_core_mod  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "androguard", fake_ag_mod)
    monkeypatch.setitem(sys.modules, "androguard.core", fake_core_mod)
    monkeypatch.setitem(sys.modules, "androguard.core.apk", fake_apk_mod)

    facts = extract.extract(str(outer_path), "invite_wrapper.zip")
    assert facts["wrapped_zip"] is True
    evaluated = rules.evaluate(facts)
    assert "ZIP_WRAPPED_APK" in evaluated["rules"]
    assert evaluated["verdict"] == "caution"
    exp = explain.explain(evaluated)
    assert exp["en"]["reasons"] and exp["hi"]["reasons"]
