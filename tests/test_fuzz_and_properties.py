"""Deterministic seeded property and fuzz test suite (1,200+ generated cases)."""
import io
import os
import random
import re
import struct
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analyzer"))

import explain  # noqa: E402
import extract  # noqa: E402
import official_signers  # noqa: E402
import rules  # noqa: E402
import scam_text  # noqa: E402

SAFE_WORD = re.compile(r"\bsafe\b", re.I)
VALID_VERDICTS = {"danger_signs", "caution", "none_found"}
VERDICT_RANK = {"none_found": 0, "caution": 1, "danger_signs": 2}

ALL_PERMS = [
    "android.permission.READ_SMS",
    "android.permission.RECEIVE_SMS",
    "android.permission.REQUEST_INSTALL_PACKAGES",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.INTERNET",
    "android.permission.CAMERA",
    "android.permission.READ_CONTACTS",
    "android.permission.ACCESS_FINE_LOCATION",
]

NAME_CORPUS = [
    "wedding_card.apk",
    "shaadi-invite.apk",
    "rto_challan_2026.apk",
    "mParivahan_update.apk",
    "DigiLocker.apk",
    "notes.apk",
    "calculator.apk",
    "../../etc/passwd.apk",
    "शगुन_निमंत्रण.apk",
    "",
]

HOST_CORPUS = [
    "sbi-kyc-update.top",
    "mparivahan.gov.in",
    "bit.ly",
    "xn--sbi-90a.com",
    "192.168.1.50",
    "hdfc@evil.xyz",
    "example.org",
]


def _rand_facts(rng: random.Random) -> dict:
    perms = [p for p in ALL_PERMS if rng.random() < 0.35]
    pkg = rng.choice(
        [
            "com.example.app",
            "com.nic.mparivahan",
            "com.digilocker.android",
            "in.gov.uidai.mAadhaarPlus",
            "org.fossify.messages",
            "com.mparivahn.fake",
            "",
        ]
    )
    return {
        "sha256": f"{rng.getrandbits(256):064x}",
        "name": rng.choice(NAME_CORPUS),
        "package": pkg,
        "permissions": perms,
        "accessibility_service": rng.random() < 0.25,
        "notification_listener": rng.random() < 0.25,
        "has_launcher": rng.random() < 0.75,
        "embedded_apk": rng.random() < 0.2,
        "telegram_bot": rng.random() < 0.2,
        "certs": [
            rng.choice(
                [
                    "54208e16ee9d321f5485a4c256b4eba2d4044caad28255d25578b50c190bd9ab",
                    f"{rng.getrandbits(256):064x}",
                ]
            )
        ]
        if rng.random() < 0.85
        else [],
        "hosts": [rng.choice(HOST_CORPUS) for _ in range(rng.randint(0, 3))],
    }


def test_rules_and_explain_properties_400_cases():
    """Verify verdict domain, monotonicity, second-signal invariant, and zero 'safe' wording across 400 seeded inputs."""
    rng = random.Random(20261218)
    for _ in range(400):
        facts = _rand_facts(rng)
        res = rules.evaluate(facts)
        assert res["verdict"] in VALID_VERDICTS
        assert isinstance(res["score"], int) and res["score"] >= 0
        assert isinstance(res["rules"], list)

        # Monotonicity: adding a severe capability never lowers score or verdict rank
        stronger = {
            **facts,
            "accessibility_service": True,
            "telegram_bot": True,
            "permissions": sorted(set(facts["permissions"]) | {"android.permission.READ_SMS"}),
        }
        res_stronger = rules.evaluate(stronger)
        assert res_stronger["score"] >= res["score"]
        assert VERDICT_RANK[res_stronger["verdict"]] >= VERDICT_RANK[res["verdict"]]

        # GuardDuty signal strictly raises or preserves severity
        gd_threat = rules.merge_second_signal(res, "THREATS_FOUND")
        assert gd_threat["verdict"] == "danger_signs"
        assert "GUARDDUTY_THREATS_FOUND" in gd_threat["rules"]
        gd_clean = rules.merge_second_signal(res, "NO_THREATS_FOUND")
        assert gd_clean["verdict"] == res["verdict"]

        # Bilingual explanation must never say the word "safe"
        exp = explain.explain(res)
        for lang in ("en", "hi"):
            assert not SAFE_WORD.search(exp[lang]["headline"])
            for reason in exp[lang]["reasons"]:
                assert not SAFE_WORD.search(reason)


def test_malformed_archives_fuzz_300_cases(tmp_path):
    """Fuzz 300 malformed, truncated, path-traversal, and oversized synthetic archives against static extractor."""
    rng = random.Random(424242)
    for idx in range(300):
        p = tmp_path / f"fuzz_{idx}.apk"
        kind = idx % 5
        if kind == 0:
            # Random garbage bytes
            p.write_bytes(rng.randbytes(rng.randint(0, 512)))
        elif kind == 1:
            # Valid empty or non-APK zip with tricky entry names
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr(rng.choice(["../../etc/passwd", "assets/data.bin", "classes.dex", "foo.apk"]), rng.randbytes(64))
            p.write_bytes(buf.getvalue())
        elif kind == 2:
            # Truncated valid zip
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("AndroidManifest.xml", b"corrupt-manifest-bytes")
            raw = buf.getvalue()
            p.write_bytes(raw[: max(1, len(raw) // 2)])
        elif kind == 3:
            # Crafted local/central header pretending huge uncompressed size (zip bomb metadata test)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("a.txt", b"x")
            raw = bytearray(buf.getvalue())
            # Corrupt central directory uncompressed size bytes if present without exploding memory
            if len(raw) > 40:
                struct.pack_into("<I", raw, len(raw) - 30, 0x7FFFFFFF)
            p.write_bytes(bytes(raw))
        else:
            # Corrupted AndroidManifest.xml inside valid ZIP
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("AndroidManifest.xml", rng.randbytes(rng.randint(1, 128)))
            p.write_bytes(buf.getvalue())

        with pytest.raises((zipfile.BadZipFile, ValueError, Exception)):
            extract.extract(str(p), rng.choice(NAME_CORPUS))


def test_text_url_and_signer_fuzz_500_cases():
    """Fuzz 500 text messages, URL strings, PII redactions, and signer records."""
    rng = random.Random(998877)
    phrases = [
        "digital arrest CBI warrant",
        "electricity bill disconnect tonight",
        "KYC expired update PAN immediately",
        "courier parcel customs fee",
        "lottery KBC prize OTP",
        "namaste happy winter festival",
        "नमस्ते बिजली बिल तुरंत जमा करें",
        "डिजिटल अरेस्ट वारंट",
        "meeting at 5pm",
        "   ",
    ]
    for _ in range(200):
        sample = " ".join(rng.choices(phrases, k=rng.randint(1, 4)))
        if rng.random() < 0.5:
            sample += f" call +9198{rng.randint(10000000, 99999999)} or pay user{rng.randint(1,99)}@okaxis"
        redacted = scam_text.redact_pii(sample)
        out = scam_text.evaluate_text(redacted)
        assert out["result"]["verdict"] in VALID_VERDICTS
        assert out["result"]["score"] >= 0
        for lang in ("en", "hi"):
            assert not SAFE_WORD.search(out["explanation"][lang]["headline"])
            for r in out["explanation"][lang]["reasons"]:
                assert not SAFE_WORD.search(r)

    url_prefixes = ["https://", "http://", "", "ftp://", "   "]
    for _ in range(200):
        pfx = rng.choice(url_prefixes)
        if pfx == "   ":
            url = "javascript:alert(1)"
        else:
            url = pfx + rng.choice(HOST_CORPUS) + rng.choice(["/update.apk", "/login", "?id=1", ""])
        if url.startswith(("ftp://", "javascript:")) or not url.strip():
            with pytest.raises(ValueError):
                scam_text.evaluate_url(url)
        else:
            out = scam_text.evaluate_url(url)
            assert out["network_requests"] == 0
            assert out["result"]["verdict"] in VALID_VERDICTS
            for lang in ("en", "hi"):
                assert not SAFE_WORD.search(out["explanation"][lang]["headline"])

    for pkg, rec in official_signers.VERIFIED_SIGNERS.items():
        real_cert = rec["certs"][0]
        assert official_signers.check_official_signer({"package": pkg, "certs": [real_cert]})["official_signer_verified"] is True
        for _ in range(25):
            fake_cert = f"{rng.getrandbits(256):064x}"
            assert official_signers.check_official_signer({"package": pkg, "certs": [fake_cert]})["official_signer_verified"] is False
