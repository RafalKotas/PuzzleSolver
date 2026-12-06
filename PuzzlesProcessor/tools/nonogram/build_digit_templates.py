"""
Builds the digit templates for digit_classifier.py from a reviewed digits_dataset.

Only VERIFIED digits are used (digits_dataset/0..9, from puzzles that pass
validation) – the _unverified folders contain fragments and are skipped.
Up to --per-class templates per digit are taken, spread over as many
puzzles as possible (round robin), so every print style is represented.

Usage (from the PuzzlesProcessor folder):
    python build_digit_templates.py                 # 200 per digit
    python build_digit_templates.py --per-class 100
    python build_digit_templates.py --force         # replace existing templates
"""

import argparse
import os
import re
import shutil
import sys
from collections import defaultdict

DATASET_DIR = "../../digits_dataset"
TEMPLATES_DIR = "../../data/nonogram/templates/logi_digits"


def puzzle_of(file_name):
    """logi_2023_10_13_col05_n2_d0.png -> logi_2023_10_13"""
    return re.sub(r"_(col|row)\d+_n\d+_d\d+\.png$", "", file_name)


def spread_over_puzzles(files, limit):
    """Takes files in turn from each puzzle (round robin) until the limit is reached."""
    by_puzzle = defaultdict(list)
    for f in sorted(files):
        by_puzzle[puzzle_of(f)].append(f)

    chosen = []
    queues = list(by_puzzle.values())
    while len(chosen) < limit and any(queues):
        for q in queues:
            if q and len(chosen) < limit:
                chosen.append(q.pop(0))
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", default=DATASET_DIR)
    parser.add_argument("--out", default=TEMPLATES_DIR)
    parser.add_argument("--per-class", type=int, default=200)
    parser.add_argument("--force", action="store_true", help="replace existing templates")
    args = parser.parse_args()

    if os.path.isdir(args.out) and os.listdir(args.out):
        if not args.force:
            sys.exit(f"'{args.out}' already exists. Use --force to replace it.")
        shutil.rmtree(args.out)

    for digit in range(10):
        src = os.path.join(args.dataset, str(digit))
        if not os.path.isdir(src):
            print(f"{digit}: no folder {src} – skipped")
            continue
        files = [f for f in os.listdir(src) if f.endswith(".png")]
        chosen = spread_over_puzzles(files, args.per_class)

        dst = os.path.join(args.out, str(digit))
        os.makedirs(dst, exist_ok=True)
        for f in chosen:
            shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
        print(f"{digit}: {len(chosen)} templates from {len({puzzle_of(f) for f in chosen})} puzzles")

    print("Saved:", args.out)


if __name__ == "__main__":
    main()
