"""python eval/score.py results.csv [--family-csv eval/manifest/sample_split.csv]
Computes held-back detection / false-alarm counts, Wilson 95% confidence intervals, and per-family recall.
"""
import argparse
import csv
import math
import sys


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Return 95% Wilson score confidence interval (low, high) in [0, 1]."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def score_file(results_path: str, family_csv: str | None = None) -> int:
    family_map: dict[str, str] = {}
    if family_csv:
        with open(family_csv, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                family_map[r["sha256"].strip().lower()] = (r.get("family") or "unknown").strip() or "unknown"

    with open(results_path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["set"] == "test"]

    for label, what in (("spyware", "detected"), ("normal", "false alarms")):
        group = [r for r in rows if r["label"] == label]
        k = sum(r["verdict"] == "danger_signs" for r in group)
        n = len(group)
        lo, hi = wilson_ci(k, n)
        caution = sum(r["verdict"] == "caution" for r in group)
        cnc = sum(r["verdict"] == "could_not_check" for r in group)
        print(
            f"{label}: {what} {k}/{n} ({(k / n * 100) if n else 0.0:.1f}%, 95% Wilson CI [{lo*100:.1f}%, {hi*100:.1f}%]); "
            f"caution {caution}; could not check {cnc}"
        )

    if any((r.get("family") or "").strip() for r in rows) or family_map:
        fam_rows: dict[str, list[dict]] = {}
        for r in rows:
            if r["label"] != "spyware":
                continue
            fam = (r.get("family") or "").strip() or family_map.get(r["sha256"].strip().lower(), "unknown")
            fam_rows.setdefault(fam, []).append(r)
        if fam_rows:
            print("per_family_spyware_recall:")
            for fam, grp in sorted(fam_rows.items(), key=lambda kv: (-len(kv[1]), kv[0])):
                k = sum(r["verdict"] == "danger_signs" for r in grp)
                n = len(grp)
                lo, hi = wilson_ci(k, n)
                caution = sum(r["verdict"] == "caution" for r in grp)
                print(f"  {fam}: {k}/{n} ({(k/n*100):.1f}%, 95% CI [{lo*100:.1f}%, {hi*100:.1f}%], caution={caution})")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Score Shagun Check held-back evaluation CSV with Wilson 95% CIs.")
    ap.add_argument("results_csv")
    ap.add_argument("--family-csv", default=None, help="Optional manifest CSV mapping sha256 -> family")
    args = ap.parse_args(argv)
    return score_file(args.results_csv, args.family_csv)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

