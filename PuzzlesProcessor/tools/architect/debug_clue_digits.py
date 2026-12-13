"""
Shows how every clue digit of ONE Architect scan was classified, with the measurements
behind the rules of classify_architect_digit (ocr_digits.py):

    value, size w x h and the features of the rules (digit_features): full-height
    columns, rows with >= 2 runs, lower rows with one thick run, arcs at the top,
    a top row with only a left stroke, holes

and saves every digit next to the other debug images of the puzzle:
    output/architect/logiMix/<year>/<month>/<puzzle>/clue_digits/
        <side>_<index>_<part>_<value>.png      the crop exactly as the classifier sees it
                                               (1:1, ink white on black)
        big/<side>_<index>_<part>_<value>.png  the same, enlarged 4x, black on white
        features.csv                           all measurements of every digit
<side> = col / row, <index> = clue number (from the left / top), <part> = digit of the
clue (2 for the second digit of 10, 11, ...), <value> = how it was read.

Usage (from the project root):
    python -m tools.architect.debug_clue_digits data/architect/logiMix/2024/01/48_1_edited.png
"""

import argparse
import contextlib
import csv
import io
import os

import cv2

from processors.architect.logiMix import ocr_digits
from processors.architect.logiMix.pipeline import process_architect_logi_mix
from processors.common.ocr_digits_common import get_inner_black_components

SCALE = 4
FEATURES = ["full_cols", "multi_rows", "one_thick_low", "two_top_arc", "left_only", "two_six_arc",
            "holes", "hole_h"]
SHORT = {"full_cols": "fullcol", "multi_rows": "multi", "one_thick_low": "1thick", "two_top_arc": "2arc",
         "left_only": "left", "two_six_arc": "6arc", "holes": "holes", "hole_h": "hole_h"}
CSV_COLUMNS = ["file", "side", "clue", "part", "value", "clue_value", "w", "h"] + FEATURES


def measure(crop):
    """crop is already retouched (clean_digit)."""
    info = dict(ocr_digits.digit_features(crop))
    info["value"] = ocr_digits.classify_architect_digit(crop)
    return info


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path")
    args = parser.parse_args()

    with contextlib.redirect_stdout(io.StringIO()):
        r = process_architect_logi_mix(args.path, debug=False)
    image = r["review"]["image"]
    out = os.path.join(r["output_dir"], "clue_digits")
    os.makedirs(os.path.join(out, "big"), exist_ok=True)
    for old in os.listdir(out):                      # results of an earlier run
        if old.endswith(".png"):
            os.remove(os.path.join(out, old))
    for old in os.listdir(os.path.join(out, "big")):
        os.remove(os.path.join(out, "big", old))
    rows = []

    print(f"columns: {r['tanksInColumns']}\nrows:    {r['tanksInRows']}\n")
    print("fullcol = columns > 90% ink (1 / 4), multi = rows with >= 2 runs (4 vs 1),\n"
          "1thick = lower rows with one thick run (2 / 7), 2arc = top 35% rows with 2 runs (2 vs 7),\n"
          "left = a top row with only a left stroke (5 / 6), 6arc = top 25% rows with 2 runs (6 vs 5),\n"
          "holes / hole_h = holes and the hole height (0 3 8 9, temporary)\n")
    print(f"{'clue':10} {'val':>3} {'w x h':>8} " + " ".join(f"{SHORT[k]:>7}" for k in FEATURES))

    # boxes in the review data are whole clues; the digits are cut out again from them
    for side, boxes, values in (("col", r["review"]["column_digits"], r["tanksInColumns"]),
                                ("row", r["review"]["row_digits"], r["tanksInRows"])):
        for i, ((x, y, w, h), value) in enumerate(zip(boxes, values)):
            clue = image[y:y + h, x:x + w]
            n, labels, stats, _ = cv2.connectedComponentsWithStats(clue)
            parts = sorted((s for s in stats[1:] if s[3] >= 0.5 * h), key=lambda s: s[0])
            for j, (px, py, pw, ph, _) in enumerate(parts):
                crop = ocr_digits.clean_digit(clue[py:py + ph, px:px + pw])   # as the classifier sees it
                m = measure(crop)
                print(f"{side} {i + 1:>2}.{j + 1:<3} {m['value']:>3} {m['w']:>3}x{m['h']:<4} "
                      + " ".join(f"{fmt(m[k]):>7}" for k in FEATURES) + f"   (clue read as {value})")
                name = f"{side}_{i + 1:02d}_{j + 1}_{m['value']}.png"
                cv2.imwrite(os.path.join(out, name), crop)
                big = cv2.resize(255 - crop, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST)
                cv2.imwrite(os.path.join(out, "big", name), big)
                rows.append([name, side, i + 1, j + 1, m["value"], value, m["w"], m["h"]]
                            + [fmt(m[k]) for k in FEATURES])

    with open(os.path.join(out, "features.csv"), "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        writer.writerows(rows)
    print(f"\nDigits ({len(rows)}): {out}\nFeatures: {os.path.join(out, 'features.csv')}")


if __name__ == "__main__":
    main()
