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
