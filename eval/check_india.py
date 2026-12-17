"""Ask MalwareBazaar which listed samples it holds. Reads metadata only; downloads no files.
Setup: get a free Auth-Key at https://auth.abuse.ch/ then:  export MB_AUTH_KEY=...
Run:   python3 check_india.py   (keep candidate_hashes.csv in the same folder)
Results go to india_hits.csv."""
import csv, json, os, time, urllib.error, urllib.parse, urllib.request

KEY = os.environ["MB_AUTH_KEY"]

def ask(**params):
    req = urllib.request.Request("https://mb-api.abuse.ch/api/v1/",
        data=urllib.parse.urlencode(params).encode(), headers={"Auth-Key": KEY})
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
        time.sleep(5 * 2 ** attempt)  # server trouble: wait longer each time
    else:
        raise SystemExit("MalwareBazaar is still failing. Run the script again later.")
    time.sleep(1)  # be gentle with a free service
    status = reply.get("query_status")
    if status not in ("ok", "hash_not_found", "no_results", "signature_not_found"):
        raise SystemExit(f"Stopped: MalwareBazaar answered {status!r}")
    return reply.get("data") if status == "ok" else []

found = {}
def keep(items, why):
    for s in items or []:
        if s.get("file_type") == "apk" and s["sha256_hash"] not in found:
            found[s["sha256_hash"]] = [s["sha256_hash"], s.get("file_name"), s.get("signature"),
                                       s.get("first_seen"), why]

def save():
    with open("india_hits.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sha256", "file_name", "family", "first_seen", "found_via"])
        w.writerows(found.values())

# Exact hashes from the India reports only. Progress is kept, so a rerun continues.
rows = list(csv.DictReader(open("candidate_hashes.csv")))
start = int(open("progress.txt").read()) if os.path.exists("progress.txt") else 0
if os.path.exists("india_hits.csv"):
    for row in list(csv.reader(open("india_hits.csv", encoding="utf-8")))[1:]:
        found[row[0]] = row

for n in range(start, len(rows)):
    data = ask(query="get_info", hash=rows[n]["hash"])
    if data:
        keep(data, rows[n]["source"])
        save()
    open("progress.txt", "w").write(str(n + 1))
    if (n + 1) % 50 == 0:
        print(f"checked {n + 1} of {len(rows)}, India APKs {len(found)}")

save()
print("Done. India APKs:", len(found))
