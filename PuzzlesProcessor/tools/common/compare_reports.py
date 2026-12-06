"""
Compares two batch reports (logs_and_notes/batch_report.txt) puzzle by puzzle.

Shows the SUMMARY of both, how statuses changed (e.g. ERROR -> OK: 60)
and lists the puzzles that got WORSE (OK -> WRONG / ERROR) – those need a look.

Usage:
    python compare_reports.py logs_and_notes/batch_report_before.txt logs_and_notes/batch_report.txt
    python compare_reports.py before.txt after.txt --list-all     # also list every changed puzzle
"""

import argparse
import re
from collections import Counter

LINE = re.compile(r"^\[(?P<puzzle>[^\]]+)\] (?P<path>\S+) - (?P<status>OK|WRONG|ERROR)(?P<rest>.*)$")
RANK = {"OK": 0, "WRONG": 1, "ERROR": 2}


def load(path):
    statuses, details = {}, {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = LINE.match(line.strip())
            if m:
                key = m["path"].replace("\\", "/")
                statuses[key] = m["status"]
                details[key] = m["rest"].strip()
    return statuses, details


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--list-all", action="store_true", help="list every puzzle whose status changed")
    args = parser.parse_args()

    before, _ = load(args.before)
    after, after_details = load(args.after)

    for name, data in (("before", before), ("after ", after)):
        c = Counter(data.values())
        print(f"{name}: OK {c['OK']:4d}   WRONG {c['WRONG']:4d}   ERROR {c['ERROR']:4d}   (total {len(data)})")

    common = before.keys() & after.keys()
    changes = Counter((before[p], after[p]) for p in common if before[p] != after[p])
    print("\nStatus changes:")
    for (b, a), n in sorted(changes.items(), key=lambda kv: (RANK[kv[0][1]] - RANK[kv[0][0]], -kv[1])):
        arrow = "better" if RANK[a] < RANK[b] else ("worse" if RANK[a] > RANK[b] else "")
        print(f"  {b:>5} -> {a:<5} {n:4d}   {arrow}")
    if not changes:
        print("  none")

    worse = sorted(p for p in common if RANK[after[p]] > RANK[before[p]])
    if worse:
        print(f"\nGOT WORSE ({len(worse)}):")
        for p in worse:
            print(f"  {before[p]} -> {after[p]}  {p}  {after_details[p]}")

    if args.list_all:
        better = sorted(p for p in common if RANK[after[p]] < RANK[before[p]])
        print(f"\nGOT BETTER ({len(better)}):")
        for p in better:
            print(f"  {before[p]} -> {after[p]}  {p}")

    only = (before.keys() ^ after.keys())
    if only:
        print(f"\n{len(only)} puzzle(s) appear in only one of the reports.")


if __name__ == "__main__":
    main()