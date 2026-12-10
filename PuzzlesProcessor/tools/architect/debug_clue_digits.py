"""
Shows how every clue digit of ONE Architect scan was classified, with the measurements
behind the rules of classify_architect_digit (ocr_digits.py):

    value, size w x h and the features of the decision tree (digit_features):
    strokes on the middle vertical line, part of the rows with 2 runs, longest series
    of 1-run rows, rows with 1 narrow run (7), narrow stem from the bottom (4),
    number of holes and the hole centre

and saves every digit crop (enlarged 4x) to review/architect/clue_digits/<tag>/,
named <side>_<index>_<part>_<value>.png, so a misread digit can be looked at.

Usage (from the project root):
    python -m tools.architect.debug_clue_digits data/architect/logiMix/2024/01/48_1_edited.png
"""

import argparse
import contextlib
import io
import os

import cv2

from processors.architect.logiMix import ocr_digits
from processors.architect.logiMix.pipeline import process_architect_logi_mix
from processors.common.ocr_digits_common import get_inner_black_components

OUT_DIR = os.path.join("review", "architect", "clue_digits")
SCALE = 4


def measure(crop):
    info = dict(ocr_digits.digit_features(crop))
    info["value"] = ocr_digits.classify_architect_digit(crop)
    holes = get_inner_black_components(crop)
    info["holes"] = len(holes)
    info["hole_cy"] = (holes[0]["y_min"] + holes[0]["y_max"]) / 2 / crop.shape[0] if len(holes) == 1 else None
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path")
    args = parser.parse_args()

    with contextlib.redirect_stdout(io.StringIO()):
        r = process_architect_logi_mix(args.path, debug=False)
    image = r["review"]["image"]
    tag = "_".join(os.path.normpath(args.path).split(os.sep)[-3:]).rsplit(".", 1)[0]
    out = os.path.join(OUT_DIR, tag)
    os.makedirs(out, exist_ok=True)

    print(f"columns: {r['tanksInColumns']}\nrows:    {r['tanksInRows']}\n")
    print("mid = strokes on the middle vertical line, 2runs = rows with 2 runs, 1series = longest\n"
          "series of 1-run rows, 7narrow = rows with 1 narrow run, 4stem = narrow stem from the bottom\n"
          "(all as part of the height); holes + hole centre / h\n")
    print(f"{'clue':10} {'val':>3} {'w x h':>8} {'mid':>3} {'2runs':>5} {'1series':>7} {'7narrow':>7} "
          f"{'4stem':>5} {'holes':>5} {'hole_cy':>7}")

    # boxes in the review data are whole clues; the digits are cut out again from them
    for side, boxes, values in (("col", r["review"]["column_digits"], r["tanksInColumns"]),
                                ("row", r["review"]["row_digits"], r["tanksInRows"])):
        for i, ((x, y, w, h), value) in enumerate(zip(boxes, values)):
            clue = image[y:y + h, x:x + w]
            n, labels, stats, _ = cv2.connectedComponentsWithStats(clue)
            parts = sorted((s for s in stats[1:] if s[3] >= 0.5 * h), key=lambda s: s[0])
            for j, (px, py, pw, ph, _) in enumerate(parts):
                crop = clue[py:py + ph, px:px + pw]
                m = measure(crop)
                hole_cy = "-" if m["hole_cy"] is None else f"{m['hole_cy']:.2f}"
                print(f"{side} {i + 1:>2}.{j + 1:<3} {m['value']:>3} {m['w']:>3}x{m['h']:<4} {m['middle_strokes']:>3} "
                      f"{m['two_runs']:5.2f} {m['one_run_series']:7.2f} {m['seven_narrow']:7.2f} "
                      f"{m['four_stem']:5.2f} {m['holes']:>5} {hole_cy:>7}   (clue read as {value})")
                big = cv2.resize(255 - crop, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST)
                cv2.imwrite(os.path.join(out, f"{side}_{i + 1:02d}_{j + 1}_{m['value']}.png"), big)
    print(f"\nCrops: {out}")


if __name__ == "__main__":
    main()
