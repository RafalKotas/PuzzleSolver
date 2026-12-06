"""
Batch processing of puzzles.

Examples:
    python batch_runner.py nonogram
    python batch_runner.py nonogram --limit 200
    python batch_runner.py nonogram --source logi --year 2023 --month 10 11
    python batch_runner.py nonogram --source logi logiMix --sample 200 --seed 1
    python batch_runner.py nonogram --year 2024 --dry-run                  # only list the files
    python batch_runner.py nonogram --limit 50 --report logs_and_notes/batch_report_test.txt
    python batch_runner.py slitherlink architect --limit 10
    python batch_runner.py all
    python batch_runner.py sudoku --file data/sudoku_type/sudoku/logiMix/2026/03/5_star_defragmentation.png

File selection (applied to every puzzle type separately):
    --source SRC ...    only these sources (e.g. logi logiMix)
    --year YYYY ...     only these years
    --month M ...       only these months (7 and 07 are the same)
    --puzzle NO ...     only these puzzle numbers (file name without .png)
    --sample N          N files chosen at random; --seed S gives a different / repeatable choice
    --limit N           at most N files (after the other filters)

Other options:
    --file PATH         process a single file (give exactly one puzzle type)
    --report PATH       where to write the report (default logs_and_notes/batch_report.txt)
    --dry-run           only print which files would be processed
    --verbose           print the full traceback on errors
    --show-stderr       do not silence stderr (silenced by default – noise from libraries)
"""

import argparse
import os
import sys
from collections import Counter

from processors.common.batch import FileResult, detect_source, process_file, run_batch
from processors.common.file_selection import add_filter_arguments, filter_from_args
from processors.registry import PUZZLE_TYPES

REPORT_PATH = os.path.join("logs_and_notes", "batch_report.txt")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("puzzles", nargs="+", choices=[*PUZZLE_TYPES, "all"],
                        help="puzzle type(s) to process")
    add_filter_arguments(parser)
    parser.add_argument("--file", help="process only this one file")
    parser.add_argument("--report", default=REPORT_PATH, help=f"report path (default {REPORT_PATH})")
    parser.add_argument("--dry-run", action="store_true", help="only list the selected files")
    parser.add_argument("--verbose", action="store_true", help="print the full traceback on errors")
    parser.add_argument("--show-stderr", action="store_true", help="do not silence stderr")
    return parser.parse_args()


def save_report(results: list[FileResult], path: str, selection: str) -> None:
    counts = Counter(r.status for r in results)
    summary = ", ".join(f"{status}: {n}" for status, n in sorted(counts.items()))

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(str(r) for r in results))
        f.write(f"\n\nSELECTION: {selection}\n")
        f.write(f"SUMMARY: {summary}\n")

    print("\n=== DONE ===")
    print(f"Summary: {summary}")
    print(f"Saved report to: {path}")


def run_single_file(puzzle_name: str, path: str, verbose: bool) -> None:
    puzzle = PUZZLE_TYPES[puzzle_name]
    source = detect_source(puzzle, path)
    print(process_file(puzzle, source, path, verbose))


def main():
    args = parse_args()

    if not args.show_stderr:
        sys.stderr = open(os.devnull, "w")

    names = list(PUZZLE_TYPES) if "all" in args.puzzles else args.puzzles

    if args.file:
        if len(names) != 1:
            sys.exit("--file needs exactly one puzzle type.")
        run_single_file(names[0], args.file, args.verbose)
        return

    file_filter = filter_from_args(args)
    results = []
    for name in names:
        results += run_batch(PUZZLE_TYPES[name], file_filter, verbose=args.verbose, dry_run=args.dry_run)

    if args.dry_run:
        return
    if not results:
        print("\nNo files selected – nothing to do (check the filters, e.g. with --dry-run).")
        return
    save_report(results, args.report, file_filter.describe())


if __name__ == "__main__":
    main()
