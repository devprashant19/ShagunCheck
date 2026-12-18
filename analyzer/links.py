"""Shared indicator linking helper with explicit evidence strength."""

STRENGTH = {
    "cert": "strong",
    "repack": "medium",
    "dex": "medium",
    "host": "weak",
}


def collect_links(tbl, facts: dict, ignore_certs: set[str] | None = None) -> tuple[set[str], list[dict]]:
    """Query IND# rows and return (unique_related_sha256s, sorted_link_summaries)."""
    ignore = ignore_certs or set()
    sha = str(facts.get("sha256") or "")
    candidates = [("cert", c) for c in facts.get("certs", []) if c not in ignore]
    if facts.get("repack_fingerprint"):
        candidates.append(("repack", facts["repack_fingerprint"]))
    for dh in facts.get("dex_hashes", [])[:1]:
        candidates.append(("dex", dh))
    for h in facts.get("hosts", []):
        candidates.append(("host", h))

    related: set[str] = set()
    links: list[dict] = []
    for kind, val in candidates:
        rows = tbl.query(
            KeyConditionExpression="pk = :p",
            ExpressionAttributeValues={":p": f"IND#{kind}#{val}"},
            Limit=25,
        ).get("Items", [])
        others = [r["sk"] for r in rows if r["sk"] != sha]
        if others:
            related.update(others)
            links.append(
                {
                    "kind": kind,
                    "strength": STRENGTH.get(kind, "weak"),
                    "indicator": val[:24],
                    "count": len(others),
                }
            )
    return related, links
