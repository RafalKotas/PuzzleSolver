"""
Wsadowe przetwarzanie zagadek.

Przykłady:
    python batch_runner.py sudoku
    python batch_runner.py slitherlink architect --limit 10
    python batch_runner.py all
    python batch_runner.py sudoku --file data/sudoku_type/sudoku/logiMix/2026/03/5_star_defragmentation.png

Opcje:
    --limit N       przetwórz maksymalnie N plików na typ zagadki
    --file PATH     przetwórz jeden plik (podaj dokładnie jeden typ zagadki)
    --verbose       wypisuj pełny traceback przy błędach
    --show-stderr   nie wyciszaj stderr (domyślnie wyciszany – szum z bibliotek)
"""

import argparse
import os
import sys
from collections import Counter

from processors.common.batch import FileResult, detect_source, process_file, run_batch
from processors.registry import PUZZLE_TYPES

REPORT_PATH = os.path.join("logs_and_notes", "batch_report.txt")


def parse_args():
    parser = argparse.ArgumentParser(description="Wsadowe przetwarzanie zagadek.")
    parser.add_argument("puzzles", nargs="+", choices=[*PUZZLE_TYPES, "all"],
                        help="typ(y) zagadek do przetworzenia")
    parser.add_argument("--limit", type=int, default=None,
                        help="maks. liczba plików na typ zagadki")
    parser.add_argument("--file", help="przetwórz tylko ten jeden plik")
    parser.add_argument("--verbose", action="store_true",
                        help="wypisuj pełny traceback przy błędach")
    parser.add_argument("--show-stderr", action="store_true",
                        help="nie wyciszaj stderr")
    return parser.parse_args()


def save_report(results: list[FileResult]) -> None:
    counts = Counter(r.status for r in results)
    summary = ", ".join(f"{status}: {n}" for status, n in sorted(counts.items()))

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(str(r) for r in results))
        f.write(f"\n\nSUMMARY: {summary}\n")

    print("\n=== DONE ===")
    print(f"Summary: {summary}")
    print(f"Saved report to: {REPORT_PATH}")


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
            sys.exit("--file wymaga podania dokładnie jednego typu zagadki.")
        run_single_file(names[0], args.file, args.verbose)
        return

    results = []
    for name in names:
        results += run_batch(PUZZLE_TYPES[name], limit=args.limit, verbose=args.verbose)

    save_report(results)


if __name__ == "__main__":
    main()
