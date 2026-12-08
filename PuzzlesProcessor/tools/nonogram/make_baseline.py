"""
Creates a "baseline": the results of the current code version on a chosen set of
nonograms, saved in logs_and_notes/baselines/<name>/, optionally compared with an
older baseline. One command instead of ~8, always with the same file names.

What it does (every step prints the command it runs):
  1. commit.txt                       – git commit of the code (+ a warning if there are
                                        uncommitted changes)
  2. batch_report.txt                 – batch_runner.py (OK / WRONG / ERROR)
  3. nonogram_features_detected.csv   – review_gallery --force (difficulty, filename, size)
  4. features_report.txt              – compare_features against the manual table
  5. with --compare-with OLD:
       compare_with_OLD.txt           – compare_feature_versions (fixed / broken per feature)
       compare_reports_with_OLD.txt   – compare_reports (status changes)
  6. NOTES.md                         – description of the version: what changed and why
                                        (you fill it in), results (filled in automatically)

The file selection options are the same as in batch_runner.py; use the SAME selection
as the baseline you compare with, otherwise the numbers are not comparable
(compare_feature_versions compares only the puzzles present in both).

Usage (from the project root):
    python -m tools.nonogram.make_baseline v0_first200 --source logi logiMix --limit 200
    python -m tools.nonogram.make_baseline v1_star_merge --source logi logiMix --limit 200 --compare-with v0_first200
    python -m tools.nonogram.make_baseline v1_star_merge --source logi logiMix --limit 200 --compare-with v0_first200 --only-compare
        (--only-compare: skip steps 2–3, re-run only the comparisons, e.g. after fixing the manual table)
"""

import argparse
import os
import shutil
import subprocess
import sys
from datetime import date

from processors.common.file_selection import add_filter_arguments, filter_from_args

BASELINES = os.path.join("logs_and_notes", "baselines", "nonogram")
MANUAL = os.path.join("logs_and_notes", "baselines", "nonogram", "nonogram_manual_features.csv")
DETECTED = os.path.join("review", "nonogram_features_detected.csv")


def filter_cli_args(args) -> list[str]:
    """The selection options as command line arguments for the other tools."""
    out = []
    for flag, value in (("--source", args.source), ("--year", args.year),
                        ("--month", args.month), ("--puzzle", args.puzzle)):
        if value:
            out += [flag, *value]
    if args.sample:
        out += ["--sample", str(args.sample), "--seed", str(args.seed)]
    if args.limit:
        out += ["--limit", str(args.limit)]
    return out


def run(cmd: list[str], capture_to: str | None = None) -> str:
    print("\n> " + " ".join(cmd), flush=True)
    if capture_to:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(result.stdout)
        with open(capture_to, "w", encoding="utf-8") as f:
            f.write(result.stdout)
        if result.returncode:
            print(result.stderr)
            sys.exit(f"Command failed: {' '.join(cmd)}")
        return result.stdout
    if subprocess.run(cmd).returncode:
        sys.exit(f"Command failed: {' '.join(cmd)}")
    return ""


def git_info() -> tuple[str, bool]:
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "processors", "utils.py"],
                                    capture_output=True, text=True).stdout.strip())
        return commit or "unknown", dirty
    except OSError:
        return "unknown (git not found)", False


def read_text(path: str) -> str:
    """
        Reads a small text file in UTF-8 or UTF-16. Windows PowerShell 5 writes
        `command > file` as UTF-16 (starts with bytes FF FE), e.g. a commit.txt
        made with `git rev-parse --short HEAD > commit.txt`.
    """
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig", errors="replace")


def section(text: str, start: str, end: str | None = None) -> str:
    """Part of a report between two marker lines (for NOTES.md)."""
    if start not in text:
        return ""
    part = text[text.index(start):]
    if end and end in part[len(start):]:
        part = part[:len(start) + part[len(start):].index(end)]
    return part.strip()


def write_notes(folder, name, selection, commit, dirty, compare_with):
    path = os.path.join(folder, "NOTES.md")
    with open(os.path.join(folder, "features_report.txt"), encoding="utf-8") as f:
        summary = section(f.read(), "SUMMARY", "=====")
    comparison = ""
    cmp_path = os.path.join(folder, f"compare_with_{compare_with}.txt") if compare_with else None
    if cmp_path and os.path.exists(cmp_path):
        with open(cmp_path, encoding="utf-8") as f:
            comparison = section(f.read(), "\nfeature ", "\n===")

    results = [f"## Results (generated {date.today()}, commit {commit}{', UNCOMMITTED CHANGES' if dirty else ''})",
               "", f"Selection: {selection}", "", "```", summary, "```"]
    if comparison:
        results += ["", f"Compared with `{compare_with}` (fixed = wrong before, right now; "
                        f"broken = right before, wrong now – details in compare_with_{compare_with}.txt):",
                    "", "```", comparison, "```"]
    results_md = "\n".join(results) + "\n"

    marker = "## Results"
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
        head = old[:old.index(marker)] if marker in old else old.rstrip() + "\n\n"
    else:
        head = (f"# {name}\n\n"
                f"## Change\n\nTODO: what was changed in the code (files, functions).\n\n"
                f"## Why\n\nTODO: which errors it should fix, with example puzzles.\n\n"
                f"## Conclusions\n\nTODO: did it work, what is left, what next.\n\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + results_md)
    print(f"\nNOTES: {path}  (fill in Change / Why / Conclusions; Results are regenerated on every run)")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="baseline name, e.g. v1_star_merge")
    add_filter_arguments(parser)
    parser.add_argument("--compare-with", metavar="OLD", help="name of an older baseline to compare with")
    parser.add_argument("--only-compare", action="store_true",
                        help="do not run batch / detection again, only the reports and comparisons")
    parser.add_argument("--skip-batch", action="store_true", help="do not run batch_runner.py (features only)")
    parser.add_argument("--manual", default=MANUAL)
    args = parser.parse_args()

    folder = os.path.join(BASELINES, args.name)
    detected = os.path.join(folder, "nonogram_features_detected.csv")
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
            run([py, "batch_runner.py", "nonogram", *filters,
                 "--report", os.path.join(folder, "batch_report.txt")])
        run([py, "-m", "tools.nonogram.review_gallery", *filters, "--force"])
        shutil.copyfile(DETECTED, detected)
        print(f"\nCopied {DETECTED} -> {detected}")

    run([py, "-m", "tools.nonogram.compare_features", "--manual", args.manual,
         "--detected", detected, "--out", os.path.join(folder, "features_report.txt")])

    if args.compare_with:
        old = os.path.join(BASELINES, args.compare_with)
        run([py, "-m", "tools.nonogram.compare_feature_versions", "--manual", args.manual,
             "--before", os.path.join(old, "nonogram_features_detected.csv"), "--after", detected,
             "--out", os.path.join(folder, f"compare_with_{args.compare_with}.txt")])
        old_report, new_report = os.path.join(old, "batch_report.txt"), os.path.join(folder, "batch_report.txt")
        if os.path.exists(old_report) and os.path.exists(new_report):
            run([py, "-m", "tools.common.compare_reports", old_report, new_report],
                capture_to=os.path.join(folder, f"compare_reports_with_{args.compare_with}.txt"))

    write_notes(folder, args.name, selection, commit, dirty, args.compare_with)
    print(f"\nDone: {folder}")


if __name__ == "__main__":
    main()