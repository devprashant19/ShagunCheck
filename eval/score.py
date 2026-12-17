"""python eval/score.py results.csv   (columns: sha256,label[spyware|normal],verdict,set)"""
import csv
import sys

rows = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")) if r["set"] == "test"]
for label, what in (("spyware", "detected"), ("normal", "false alarms")):
    group = [r for r in rows if r["label"] == label]
    print(
        f"{label}: {what} {sum(r['verdict'] == 'danger_signs' for r in group)}/{len(group)}; "
        f"caution {sum(r['verdict'] == 'caution' for r in group)}; "
        f"could not check {sum(r['verdict'] == 'could_not_check' for r in group)}"
    )
