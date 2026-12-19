"""Ask MalwareBazaar which listed samples it holds. Reads metadata only; downloads no files.
Setup: get a free Auth-Key at https://auth.abuse.ch/ then:  export MB_AUTH_KEY=...
Run:   python eval/check_india.py --candidates eval/manifest/candidate_hashes.csv --out eval/manifest/india_hits.csv
"""
import argparse, csv, json, os, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

KEY = os.environ["MB_AUTH_KEY"]


def ask(**params):
    req = urllib.request.Request(
        "https://mb-api.abuse.ch/api/v1/",
        data=urllib.parse.urlencode(params).encode(),
        headers={"Auth-Key": KEY, "User-Agent": "ShagunCheck-Meta/1.0"},
    )
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                reply = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(5 * 2 ** attempt)
    else:
        raise SystemExit("MalwareBazaar is still failing. Run the script again later.")
    time.sleep(1)
    status = reply.get("query_status")
    if status not in ("ok", "hash_not_found", "no_results", "signature_not_found"):
        raise SystemExit(f"Stopped: MalwareBazaar answered {status!r}")
    return reply.get("data") if status == "ok" else []


def run_check(candidates_path: Path, out_path: Path, progress_path: Path) -> int:
    found: dict[str, list] = {}

    def keep(items, why):
        for s in items or []:
            if s.get("file_type") == "apk" and s["sha256_hash"] not in found:
                found[s["sha256_hash"]] = [
                    s["sha256_hash"],
                    s.get("file_name"),
                    s.get("signature"),
                    s.get("first_seen"),
                    why,
                ]

    def save():
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["sha256", "file_name", "family", "first_seen", "found_via"])
            w.writerows(found.values())

    rows = list(csv.DictReader(open(candidates_path, encoding="utf-8")))
    start = int(progress_path.read_text(encoding="utf-8")) if progress_path.exists() else 0
    if out_path.exists():
        for row in list(csv.reader(open(out_path, encoding="utf-8")))[1:]:
            found[row[0]] = row

    for n in range(start, len(rows)):
        data = ask(query="get_info", hash=rows[n]["hash"])
        if data:
            keep(data, rows[n]["source"])
            save()
        progress_path.write_text(str(n + 1), encoding="utf-8")
        if (n + 1) % 20 == 0:
            print(f"checked {n + 1} of {len(rows)}, India APKs {len(found)}")

    save()
    print("Done. India APKs:", len(found))
    return len(found)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Metadata-only MalwareBazaar check for India threat-report hashes.")
    ap.add_argument("--candidates", default="candidate_hashes.csv")
    ap.add_argument("--out", default="india_hits.csv")
    ap.add_argument("--progress", default="progress.txt")
    args = ap.parse_args()
    run_check(Path(args.candidates), Path(args.out), Path(args.progress))
