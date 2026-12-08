"""
Creates an Architect "baseline": the results of the current code version on a chosen set
of puzzles, saved in logs_and_notes/baselines/architect/<name>/, optionally compared
with an older baseline. The same steps and file names as tools/nonogram/make_baseline.

What it does (every step prints the command it runs):
  1. commit.txt                        – git commit of the code (+ a warning if there are
                                         uncommitted changes)
  2. batch_report.txt                  – batch_runner.py architect (OK / WRONG / ERROR);
                                         skipped with --skip-batch
  3. architect_features_detected.csv   – collect_features --force (difficulty, filename, size,
                                         clues, sums, houses)
  4. features_report.txt, problems.csv – compare_features against the manual table
                                         (the gallery is refreshed in review/architect/problems.html)
  5. with --compare-with OLD:
       compare_with_OLD.txt            – compare_feature_versions (fixed / broken per feature)
       compare_reports_with_OLD.txt    – compare_reports (status changes), if both have a batch report
  6. NOTES.md                          – what changed and why (you fill it in),
                                         results (filled in automatically)

Use the SAME selection as the baseline you compare with. Puzzles missing in the manual
table are processed but not compared (they are listed at the end of features_report.txt).

Usage (from the project root):
    python -m tools.architect.make_baseline v0_start --skip-batch
    python -m tools.architect.make_baseline v1_merge_digits70 --skip-batch --compare-with v0_start
    python -m tools.architect.make_baseline v1_merge_digits70 --compare-with v0_start --only-compare
        (--only-compare: skip steps 2–3, re-run only the comparisons, e.g. after the manual
         table got new or fixed rows)
"""

import argparse
import os
import shutil
import sys

from processors.common.file_selection import add_filter_arguments, filter_from_args
from tools.nonogram.make_baseline import filter_cli_args, git_info, read_text, run, write_notes

BASELINES = os.path.join("logs_and_notes", "baselines", "architect")
MANUAL = os.path.join("logs_and_notes", "architect_manual_features.csv")
DETECTED = os.path.join("review", "architect", "architect_features_detected.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="baseline name, e.g. v1_merge_digits70")
    add_filter_arguments(parser)
    parser.add_argument("--compare-with", metavar="OLD", help="name of an older baseline to compare with")
    parser.add_argument("--only-compare", action="store_true",
                        help="do not run batch / detection again, only the reports and comparisons")
    parser.add_argument("--skip-batch", action="store_true", help="do not run batch_runner.py (features only)")
    parser.add_argument("--manual", default=MANUAL)
    args = parser.parse_args()

    folder = os.path.join(BASELINES, args.name)
    detected = os.path.join(folder, "architect_features_detected.csv")
    py = sys.executable
    selection = filter_from_args(args).describe()
    filters = filter_cli_args(args)

    if args.compare_with and not os.path.isdir(os.path.join(BASELINES, args.compare_with)):
        sys.exit(f"No baseline {args.compare_with!r} in {BASELINES}")
    if args.only_compare and not os.path.exists(detected):
        sys.exit(f"--only-compare needs an existing {detected}")
    os.makedirs(folder, exist_ok=True)

    commit, dirty = git_info()
    commit_file = os.path.join(folder, "commit.txt")
    if args.only_compare and os.path.exists(commit_file):
        first = read_text(commit_file).splitlines()[0].strip()   # keep the commit the results came from
        commit, dirty = first.split(" ")[0] or "unknown", "uncommitted" in first
    if not args.only_compare:
        if dirty:
            print("WARNING: processors/ or utils.py has uncommitted changes – "
                  "commit first, so the baseline belongs to a known code version.")
        with open(commit_file, "w", encoding="utf-8") as f:
            f.write(f"{commit}{' + uncommitted changes' if dirty else ''}\nselection: {selection}\n")

        if not args.skip_batch:
            run([py, "batch_runner.py", "architect", *filters,
                 "--report", os.path.join(folder, "batch_report.txt")])
        run([py, "-m", "tools.architect.collect_features", *filters, "--force"])
        shutil.copyfile(DETECTED, detected)
        print(f"\nCopied {DETECTED} -> {detected}")

    run([py, "-m", "tools.architect.compare_features", "--manual", args.manual,
         "--detected", detected, "--out", folder])

    if args.compare_with:
        old = os.path.join(BASELINES, args.compare_with)
        run([py, "-m", "tools.architect.compare_feature_versions", "--manual", args.manual,
             "--before", os.path.join(old, "architect_features_detected.csv"), "--after", detected,
             "--out", os.path.join(folder, f"compare_with_{args.compare_with}.txt")])
        old_report, new_report = os.path.join(old, "batch_report.txt"), os.path.join(folder, "batch_report.txt")
        if os.path.exists(old_report) and os.path.exists(new_report):
            run([py, "-m", "tools.common.compare_reports", old_report, new_report],
                capture_to=os.path.join(folder, f"compare_reports_with_{args.compare_with}.txt"))

    write_notes(folder, args.name, selection, commit, dirty, args.compare_with)
    print(f"\nDone: {folder}")


if __name__ == "__main__":
    main()
