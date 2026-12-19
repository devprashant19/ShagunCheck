"""Verified official app signing certificates (built strictly from recorded verified sources)."""
import re

VERIFIED_SIGNERS = {
    "com.nic.mparivahan": {
        "package": "com.nic.mparivahan",
        "publisher": "National Informatics Centre (NIC / MoRTH)",
        "aliases": ["mparivahan", "mparivhaan", "parivahan", "echallan"],
        "certs": ["54208e16ee9d321f5485a4c256b4eba2d4044caad28255d25578b50c190bd9ab"],
        "source": "APKMirror verified signature record for NextGen mParivahan (CN=PMU Transport, O=National Informatics Centre)",
    },
    "com.digilocker.android": {
        "package": "com.digilocker.android",
        "publisher": "National eGovernance Division (MeitY)",
        "aliases": ["digilocker"],
        "certs": ["5cb0d90e404df479494ff46a3550a93d71f370c4e49cad659ec7a6f009d6d9f0"],
        "source": "APKMirror verified signature record for DigiLocker (CN=Digi locker, NeGD MeitY)",
    },
    "in.gov.uidai.mAadhaarPlus": {
        "package": "in.gov.uidai.mAadhaarPlus",
        "publisher": "Unique Identification Authority of India (UIDAI)",
        "aliases": ["maadhaar", "aadhaar"],
        "certs": ["3cdd88cd0e9e0e2c46a56dde08976c204529a731010d7995754a8b79072b2ffc"],
        "source": "APKMirror verified signature record for mAadhaar v3.19.0 (Google Play App Signing)",
    },
    "org.fossify.messages": {
        "package": "org.fossify.messages",
        "publisher": "Fossify (F-Droid verified release)",
        "aliases": ["fossify messages"],
        "certs": ["affdb124d3f4720c2f98dbca9eacba0514fba4306e20a2786c861c3c0d6ff292"],
        "source": "F-Droid release org.fossify.messages_27.apk verified via sha256 extraction",
    },
    "in.gov.umang.negd.g2c": {
        "package": "in.gov.umang.negd.g2c",
        "publisher": "National eGovernance Division (UMANG, MeitY)",
        "aliases": ["umang"],
        "certs": ["d30df2e79010f6c0b91dc467cdfab405d20899109dc2f1b63ddd6cedfbfee5fc"],
        "source": "APKMirror verified signature record for UMANG v2.23.5 (CN=UMANG, O=MeitY, Government of India)",
    },
    "cris.org.in.prs.ima": {
        "package": "cris.org.in.prs.ima",
        "publisher": "Indian Railway Catering & Tourism Corp (IRCTC)",
        "aliases": ["irctc rail connect", "irctc connect"],
        "certs": ["c755578fba433a036704ed9c3c81b1731df700c419a9ed52aefcb4791e6ae286"],
        "source": "APKMirror verified signature record for IRCTC Rail Connect (CN=IRCTC Connect, O=IRCTC Ltd)",
    },
    "net.one97.paytm": {
        "package": "net.one97.paytm",
        "publisher": "Paytm (One97 Communications Ltd.)",
        "aliases": ["paytm upi", "paytm secure"],
        "certs": ["6cc26cfce7ef3e839102d19da83be4caa855120b351d949287d05a06a2ea65ca"],
        "source": "APKMirror verified signature record for Paytm v10.82.5 (CN=Paytm, O=Paytm, Noida)",
    },
    "com.paytm.business": {
        "package": "com.paytm.business",
        "publisher": "Paytm for Business (One97 Communications Ltd.)",
        "aliases": ["paytm for business", "paytm business"],
        "certs": ["7bf1d96149a97275e2ce386bbbf24926fe75c3505041252dd4e1a6345b44f052"],
        "source": "APKMirror verified signature record for Paytm for Business v9.49.6 (CN=Paytm Business App)",
    },
    "com.google.android.apps.nbu.paisa.user": {
        "package": "com.google.android.apps.nbu.paisa.user",
        "publisher": "Google Pay (Google LLC)",
        "aliases": ["google pay", "googlepay", "gpay"],
        "certs": ["c17b8e3e427bfcd99cc65ec24ff53ae917424292d723615b74636468e3223c0b"],
        "source": "APKMirror verified signature record for Google Pay / Tez (CN=paisa_android_client, O=Google Inc.)",
    },
    "com.hdfcbank.payzapp": {
        "package": "com.hdfcbank.payzapp",
        "publisher": "HDFC Bank Ltd. (PayZapp)",
        "aliases": ["hdfc payzapp", "payzapp"],
        "certs": ["ca03ec881c6c1099cb1868c72b50a3442ac75e2386f906dfcd0783f90dc3633d"],
        "source": "APKMirror verified signature record for HDFC PayZapp (Wibmo / enStage Mobile Team)",
    },
    "com.whatsapp": {
        "package": "com.whatsapp",
        "publisher": "WhatsApp LLC",
        "aliases": ["whatsapp messenger"],
        "certs": ["3987d043d10aefaf5a8710b3671418fe57e0e19b653c9df82558feb5ffce5d44"],
        "source": "APKMirror verified signature record for WhatsApp Messenger (O=WhatsApp Inc.)",
    },
    "org.telegram.messenger": {
        "package": "org.telegram.messenger",
        "publisher": "Telegram FZ-LLC",
        "aliases": ["telegram messenger"],
        "certs": ["49c1522548ebacd46ce322b6fd47f6092bb745d0f88082145caf35e14dcc38e1"],
        "source": "APKMirror verified signature record for Telegram (CN=Nikolay Kudashov)",
    },
    "org.thoughtcrime.securesms": {
        "package": "org.thoughtcrime.securesms",
        "publisher": "Signal Foundation",
        "aliases": ["signal private messenger"],
        "certs": ["29f34e5f27f211b424bc5bf9d67162c0eafba2da35af35c16416fc446276ba26"],
        "source": "APKMirror verified signature record for Signal Private Messenger (CN=Whisper Systems)",
    },
    "com.truecaller": {
        "package": "com.truecaller",
        "publisher": "True Software Scandinavia AB",
        "aliases": ["truecaller"],
        "certs": ["7712b5f255f2c85b8b164519116ac4381bb9a3582dcdd2b73ac06ee7464913ae"],
        "source": "APKMirror verified signature record for Truecaller (CN=truecaller)",
    },
    "com.google.android.apps.messaging": {
        "package": "com.google.android.apps.messaging",
        "publisher": "Google Messages (Google LLC)",
        "aliases": ["google messages"],
        "certs": ["cc75526d6c0f80ac3b3a84eb44838440dbbe6b124443a7c7d7bd19182ac022c9"],
        "source": "APKMirror verified signature record for Google Messages (CN=googlemessaging, O=Google Inc.)",
    },
}


def load_signers(ddb_table=None) -> dict:
    """Return merged verified signer registry from built-in records + DynamoDB SIGNER# items."""
    merged = {k: dict(v) for k, v in VERIFIED_SIGNERS.items()}
    if ddb_table is None:
        return merged
    try:
        items, lek = [], None
        while True:
            kw = {"FilterExpression": "begins_with(pk, :p)", "ExpressionAttributeValues": {":p": "SIGNER#"}}
            if lek:
                kw["ExclusiveStartKey"] = lek
            resp = ddb_table.scan(**kw)
            items.extend(resp.get("Items", []))
            lek = resp.get("LastEvaluatedKey")
            if not lek:
                break
        for item in items:
            pkg = str(item.get("package") or item.get("pk", "").removeprefix("SIGNER#")).strip()
            if not pkg:
                continue
            merged[pkg] = {
                "package": pkg,
                "publisher": str(item.get("publisher", pkg)),
                "aliases": [str(a).lower() for a in item.get("aliases", []) if a],
                "certs": [str(c).lower() for c in item.get("certs", []) if c],
                "source": str(item.get("source", "DynamoDB SIGNER registry")),
            }
    except Exception:
        pass
    return merged


BRAND_TOKENS = {
    "com.nic.mparivahan": ("mparivahan", "parivahan", "echallan"),
    "com.digilocker.android": ("digilocker",),
    "in.gov.uidai.mAadhaarPlus": ("maadhaar", "maadhaarplus"),
    "in.gov.umang.negd.g2c": ("umang",),
    "cris.org.in.prs.ima": ("irctc",),
    "net.one97.paytm": ("paytm",),
    "com.hdfcbank.payzapp": ("payzapp",),
    "com.whatsapp": ("whatsapp",),
}


def _levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def _norm_pkg(s: str) -> str:
    return (
        str(s or "")
        .lower()
        .replace("0", "o")
        .replace("1", "l")
        .replace("3", "e")
        .replace("5", "s")
        .replace("rn", "m")
        .replace("vv", "w")
    )


def detect_lookalike_package(package: str, signers: dict | None = None) -> dict:
    """Detect typosquatted or homoglyph Android package names targeting verified official apps."""
    pkg = str(package or "").strip()
    if not pkg or "." not in pkg:
        return {"lookalike_package": False, "lookalike_target": None}
    registry = signers or VERIFIED_SIGNERS
    if pkg in registry:
        return {"lookalike_package": False, "lookalike_target": None}
    pkg_l = pkg.lower()
    pkg_norm = _norm_pkg(pkg_l)
    segs = [re.sub(r"[^a-z0-9]", "", s) for s in pkg_l.split(".") if len(s) >= 6]
    segs_norm = [re.sub(r"[^a-z0-9]", "", _norm_pkg(s)) for s in pkg_l.split(".") if len(s) >= 6]

    for ref_pkg, entry in registry.items():
        ref_l = ref_pkg.lower()
        if pkg_l == ref_l:
            return {"lookalike_package": False, "lookalike_target": None}
        if abs(len(pkg_norm) - len(ref_l)) <= 2 and _levenshtein(pkg_norm, _norm_pkg(ref_l)) <= 2:
            return {"lookalike_package": True, "lookalike_target": ref_pkg, "matched_app": entry.get("publisher")}
        tokens = BRAND_TOKENS.get(ref_pkg) or tuple(
            a.replace(" ", "") for a in entry.get("aliases", []) if len(a) >= 7
        )
        for tok in tokens:
            max_d = 2 if len(tok) >= 8 else 1
            for s, sn in zip(segs, segs_norm):
                if abs(len(sn) - len(tok)) <= max_d and (_levenshtein(sn, tok) <= max_d or _levenshtein(s, tok) <= max_d):
                    return {"lookalike_package": True, "lookalike_target": ref_pkg, "matched_app": entry.get("publisher")}
    return {"lookalike_package": False, "lookalike_target": None}


def check_official_signer(facts: dict, signers: dict | None = None) -> dict:
    """Check whether an app claiming an official package or name carries the verified signer cert."""
    registry = signers or VERIFIED_SIGNERS
    pkg = str(facts.get("package") or "").strip()
    name_norm = re.sub(r"[^a-z0-9]+", "", str(facts.get("name") or "").lower())
    certs = {str(c).lower() for c in facts.get("certs", []) if c}

    matched = registry.get(pkg)
    if not matched and name_norm:
        for entry in registry.values():
            if any(re.sub(r"[^a-z0-9]+", "", a.lower()) in name_norm for a in entry.get("aliases", [])):
                matched = entry
                break
    if not matched:
        return {"matched_app": None, "official_signer_verified": None}
    expected = {str(c).lower() for c in matched.get("certs", [])}
    verified = bool(certs and (certs & expected))
    return {
        "matched_app": matched["publisher"],
        "official_signer_verified": verified,
        "signer_source": matched.get("source", ""),
    }
