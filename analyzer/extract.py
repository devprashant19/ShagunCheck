"""Static extraction only. The file is parsed, never installed or executed."""
import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile

MAX_UNPACKED = 400 * 1024 * 1024
MAX_ENTRIES = 20000
BOT = re.compile(rb"api\.telegram\.org|\b\d{8,10}:[A-Za-z0-9_-]{35}\b")
URL = re.compile(rb"https?://([A-Za-z0-9.-]{4,80}\.[A-Za-z]{2,12}|\d{1,3}(?:\.\d{1,3}){3})")
IGNORE = ("android.com", "google.com", "w3.org", "apache.org", "googleapis.com")
NS = "{http://schemas.android.com/apk/res/android}"


class EncryptedArchiveError(ValueError):
    """Raised when an archive contains password-encrypted entries that cannot be inspected."""


def check_zip(path):
    with zipfile.ZipFile(path) as z:  # raises BadZipFile for non-archives
        infos = z.infolist()
        if len(infos) > MAX_ENTRIES or sum(i.file_size for i in infos) > MAX_UNPACKED:
            raise ValueError("archive too large to analyse")


def extract(path: str, name: str) -> dict:
    check_zip(path)
    with open(path, "rb") as f:
        outer_sha = hashlib.file_digest(f, "sha256").hexdigest()
    with zipfile.ZipFile(path) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        names = {i.filename for i in infos}
        if "AndroidManifest.xml" not in names:
            if any(i.flag_bits & 0x1 for i in infos):
                raise EncryptedArchiveError("password-protected archive cannot be inspected")
            apks = [i for i in infos if i.filename.lower().endswith(".apk")]
            if not apks:
                raise ValueError("not a readable APK")
            target = max(apks, key=lambda i: i.file_size)
            with tempfile.TemporaryDirectory() as d:
                inner_path = os.path.join(d, "inner.apk")
                with z.open(target) as src, open(inner_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                return _extract_apk(inner_path, name, wrapped_zip=True, file_sha=outer_sha)
    return _extract_apk(path, name, wrapped_zip=False, file_sha=outer_sha)


def _extract_apk(path: str, name: str, wrapped_zip: bool = False, file_sha: str | None = None) -> dict:
    check_zip(path)
    from androguard.core.apk import APK
    from loguru import logger

    logger.disable("androguard")  # keep file contents and debug noise out of CloudWatch
    with zipfile.ZipFile(path) as z_chk:
        zip_tamper = any(i.flag_bits & 0x1 for i in z_chk.infolist() if not i.is_dir())
    try:
        apk = APK(path)
        valid = apk.is_valid_APK()
    except RuntimeError as exc:
        if "encrypted" in str(exc).lower() or "password" in str(exc).lower():
            raise EncryptedArchiveError("password-protected archive cannot be inspected") from exc
        raise
    if not valid:
        if zip_tamper:
            raise EncryptedArchiveError("password-protected archive cannot be inspected")
        raise ValueError("not a readable APK")
    services = apk.get_android_manifest_xml().findall(".//service")
    perms = {s.get(NS + "permission") for s in services}
    acc = "android.permission.BIND_ACCESSIBILITY_SERVICE" in perms
    notif = "android.permission.BIND_NOTIFICATION_LISTENER_SERVICE" in perms
    has_launcher = apk.get_main_activity() is not None
    bot, hosts, embedded = False, set(), False
    dex_hashes = []
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            if i.filename.lower().endswith(".apk"):
                embedded = True
            if i.filename.endswith(".dex") or i.filename.startswith("assets/"):
                try:
                    data = z.read(i)
                except RuntimeError:
                    zip_tamper = True
                    continue
                if i.filename.endswith(".dex"):
                    dex_hashes.append(hashlib.sha256(data).hexdigest())
                bot = bot or bool(BOT.search(data))
                hosts |= {m.decode() for m in URL.findall(data)}
    sha = file_sha
    if not sha:
        with open(path, "rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
    ders = apk.get_certificates_der_v3() or apk.get_certificates_der_v2()
    if not ders:  # v1-only signatures
        ders = [apk.get_certificate_der(s) for s in apk.get_signature_names()]
    permissions = sorted(apk.get_permissions())
    dex_sorted = sorted(set(dex_hashes))
    repack_blob = json.dumps(
        {
            "permissions": permissions,
            "acc": acc,
            "notif": notif,
            "launcher": has_launcher,
            "dex": dex_sorted,
        },
        sort_keys=True,
    ).encode()
    return {
        "sha256": sha,
        "name": name,
        "package": apk.get_package(),
        "permissions": permissions,
        "accessibility_service": acc,
        "notification_listener": notif,
        "has_launcher": has_launcher,
        "embedded_apk": embedded,
        "wrapped_zip": wrapped_zip,
        "zip_tamper": zip_tamper,
        "telegram_bot": bot,
        "certs": sorted({hashlib.sha256(c).hexdigest() for c in ders}),
        "hosts": sorted(h for h in hosts if not h.endswith(IGNORE))[:50],
        "dex_hashes": dex_sorted[:20],
        "repack_fingerprint": hashlib.sha256(repack_blob).hexdigest(),
    }
