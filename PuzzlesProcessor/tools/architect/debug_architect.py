"""
Runs the Architect (logiMix) pipeline on ONE scan in debug mode and prints what was read:
difficulty, filename, size, clue numbers, the board, and the consistency checks:
    - sum of row clues == sum of column clues
    - number of tanks (= clue sum) == number of houses on the board (1 tank per house)
    - number of row / column clues == height / width of the grid

Debug images are written by the pipeline to output/architect/logiMix/<year>/<month>/<no>/;
the script lists them in the order of the pipeline steps.

Usage (from the project root):
    python -m tools.architect.debug_architect data/architect/logiMix/2025/03/6.png
"""

import argparse
import contextlib
import io
import os
import re
import sys

from processors.architect.logiMix.pipeline import process_architect_logi_mix


def mark(ok):
    return "OK " if ok else "BAD"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="scan of an Architect puzzle")
    parser.add_argument("--quiet", action="store_true", help="hide prints from the pipeline")
    args = parser.parse_args()

    if not os.path.exists(args.path):
        sys.exit(f"No such file: {args.path}")

    if args.quiet:
        with contextlib.redirect_stdout(io.StringIO()):
            r = process_architect_logi_mix(args.path, debug=True)
    else:
        r = process_architect_logi_mix(args.path, debug=True)

    rows, cols, board = r["tanksInRows"], r["tanksInColumns"], r["board"]
    houses = sum(cell == "H" for row in board for cell in row)

    print("\n=== RESULT ===")
    print(f"file        : {r['path']}")
    print(f"puzzle      : logiMix {r['year']}/{r['month']} no. {r['puzzle_id']}")
    print(f"filename    : {r['filename']}")
    print(f"difficulty  : {r['difficulty']}")
    print(f"size        : {r['height']} rows x {r['width']} columns")
    print(f"row clues   : {rows}  (count {len(rows)}, sum {sum(rows)})")
    print(f"column clues: {cols}  (count {len(cols)}, sum {sum(cols)})")
    print(f"houses      : {houses}")
    print("board:")
    for row in board:
        print("   " + " ".join(row))

    print("\n=== CHECKS ===")
    print(f"{mark(len(rows) == r['height'])} row clues count == height     ({len(rows)} vs {r['height']})")
    print(f"{mark(len(cols) == r['width'])} column clues count == width   ({len(cols)} vs {r['width']})")
    print(f"{mark(sum(rows) == sum(cols))} row sum == column sum          ({sum(rows)} vs {sum(cols)})")
    print(f"{mark(sum(rows) == houses)} tanks == houses                ({sum(rows)} vs {houses})")
    widths = {len(row) for row in board}
    print(f"{mark(len(widths) == 1)} all board rows equally long   ({sorted(widths)})")

    out = r["output_dir"]
    print(f"\n=== DEBUG IMAGES ({out}) ===")
    if os.path.isdir(out):
        def step_key(name):
            m = re.match(r"step_?(\d+)", name, re.IGNORECASE)      # step1_..., STEP_15_...
            return (int(m.group(1)) if m else 999, name.lower())
        for name in sorted(os.listdir(out), key=step_key):
            print("  " + name)


if __name__ == "__main__":
    main()
