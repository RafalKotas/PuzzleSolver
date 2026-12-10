import numpy as np
from processors.common.ocr_digits_common import get_inner_black_components

# Size limits come from get_architect_params in pipeline.py
# (measured clue digits: "6" puzzles 29-56 x 98-101 px, others 23-48 x 74-76 px).
def filter_digit_components(components, min_w=20, max_w=60, min_h=70, max_h=100):
    digits = []
    for comp in components:
        x, y, w, h = comp["bbox"]
        if min_w <= w <= max_w and min_h <= h <= max_h:
            digits.append(comp)
    return digits

# Digits of one clue number (e.g. 1 and 0 of "10") lie closer than this;
# neighbouring clues are one cell apart (~110-150 px).
MERGE_MAX_CENTROID_DISTANCE = 70

# A clue number lies right next to the grid: at most this many px between the number
# (all its digits) and the grid. Further components (e.g. pieces of a star that pass the
# wider digit size filter) are not clues.
CLUE_MAX_GAP = 100

def split_digits(digits, region_left, region_top, region_right=None, region_bottom=None,
                 max_gap=CLUE_MAX_GAP):
    """
    Splits clue digits into column clues (above the grid) and row clues (left of it),
    joins digits of two-digit numbers (see merge_close_digits) and keeps only real clues:
      - column clues: centre between the left and right edge of the grid,
        at most max_gap px above it,
      - row clues: centre between the top and bottom edge of the grid,
        at most max_gap px left of it.
    So pieces of the stars (top left, outside the grid columns) are never clues.
    region_right / region_bottom = None: no check in that direction (old behaviour).
    """
    top_digits = []
    left_digits = []

    for d in digits:
        x, y, w, h = d["bbox"]

        if y < region_top:
            top_digits.append(d)
        elif x < region_left:
            left_digits.append(d)

    def inside(v, lo, hi):
        return lo <= v and (hi is None or v <= hi)

    top = [c for c in merge_close_digits(top_digits)
           if region_top - (c["bbox"][1] + c["bbox"][3]) <= max_gap
           and inside(c["bbox"][0] + c["bbox"][2] / 2, region_left, region_right)]
    left = [c for c in merge_close_digits(left_digits)
            if region_left - (c["bbox"][0] + c["bbox"][2]) <= max_gap
            and inside(c["bbox"][1] + c["bbox"][3] / 2, region_top, region_bottom)]
    return top, left

def bbox_center(bbox):
    x, y, w, h = bbox
    return x + w / 2, y + h / 2

def merge_close_digits(digits, max_distance=MERGE_MAX_CENTROID_DISTANCE):
    """
    Joins digits whose centres are at most max_distance px apart into one clue
    (single linkage: 1 - 1 - ... chains are joined too).
    Returns one dict per clue:
        "bbox"  - box around all its digits (used for sorting and debug images)
        "parts" - its digits sorted left to right (each with its own "bbox")
    """
    n = len(digits)
    parent = list(range(n))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    centers = [bbox_center(d["bbox"]) for d in digits]
    for i in range(n):
        for j in range(i + 1, n):
            dx = centers[i][0] - centers[j][0]
            dy = centers[i][1] - centers[j][1]
            if dx * dx + dy * dy <= max_distance * max_distance:
                parent[root(i)] = root(j)

    groups = {}
    for i in range(n):
        groups.setdefault(root(i), []).append(digits[i])

    clues = []
    for parts in groups.values():
        parts = sorted(parts, key=lambda d: d["bbox"][0])
        x0 = min(d["bbox"][0] for d in parts)
        y0 = min(d["bbox"][1] for d in parts)
        x1 = max(d["bbox"][0] + d["bbox"][2] for d in parts)
        y1 = max(d["bbox"][1] + d["bbox"][3] for d in parts)
        clues.append({"bbox": (x0, y0, x1 - x0, y1 - y0), "parts": parts})
    return clues

def sort_digits_top(digits):
    return sorted(digits, key=lambda d: d["bbox"][0])

def sort_digits_left(digits):
    return sorted(digits, key=lambda d: d["bbox"][1])

# Columns around the middle of the digit (fractions of its width) used to count the strokes.
MIDDLE_BAND = (0.4, 0.6)
# Ink runs shorter than this (px) are noise, not strokes.
MIN_STROKE = 2

def count_strokes_in_column(column, min_stroke=MIN_STROKE):
    """Number of separate ink runs (255) in one pixel column, top to bottom."""
    ink = np.concatenate(([0], (column == 255).astype(np.int8), [0]))
    starts = np.flatnonzero(np.diff(ink) == 1)
    ends = np.flatnonzero(np.diff(ink) == -1)
    return int(np.sum(ends - starts >= min_stroke))

def middle_strokes(img, band=MIDDLE_BAND):
    """
    How many horizontal strokes a vertical line through the middle of the digit
    crosses: 7 -> 2 (top bar + diagonal), 3 / 5 / 2 -> 3 (top, middle, bottom).
    Median over the columns of the middle band, so one odd column does not decide.
    """
    h, w = img.shape
    x0 = int(w * band[0])
    x1 = max(x0 + 1, int(round(w * band[1])))
    return int(np.median([count_strokes_in_column(img[:, x]) for x in range(x0, x1)]))

# ---------------------------------------------------------------------------
# Digit classification (decision tree on ink runs in rows and columns)
# ---------------------------------------------------------------------------
# Ink = 255 ("white" in the debug images), paper = 0. A "run" is a continuous piece of
# ink in one pixel row or column, at least MIN_STROKE px long.
#
# a)   >= 3 strokes on the middle vertical line:              2, 3, 5, 6, 8, 9
#   aa)  < TWO_RUNS_MIN of the rows have 2 runs:               2, 5
#     aaa) longest unbroken series of rows with 1 run >= ONE_RUN_SERIES_MIN of the height -> 2
#     aab) otherwise                                           -> 5
#   ab)  >= TWO_RUNS_MIN of the rows have 2 runs:              3, 6, 8, 9   (by the holes)
#          0 holes -> 3, 2 holes -> 8, 1 hole -> 6 (hole centre in the lower half) / 9
# b)   < 3 strokes on the middle vertical line:               0, 1, 4, 7
#   ba)  width < ONE_MAX_WIDTH                                 -> 1
#   bb)  otherwise:                                            0, 4, 7
#     bba) >= SEVEN_NARROW_MIN of the rows have 1 run narrower than SEVEN_NARROW_WIDTH
#          of the width                                        -> 7
#     bbb) otherwise:                                          0, 4
#       bbba) series of rows from the bottom with 1 run narrower than FOUR_STEM_WIDTH
#             of the width >= FOUR_STEM_MIN of the height (the stem of 4)  -> 4
#       bbbb) otherwise                                        -> 0

MIDDLE_STROKES_MIN = 3        # a / b
TWO_RUNS_MIN = 0.30           # aa / ab: part of the rows with exactly 2 runs
ONE_RUN_SERIES_MIN = 0.60     # aaa / aab: unbroken series of 1-run rows, part of the height
ONE_MAX_WIDTH = 35            # ba: px
SEVEN_NARROW_MIN = 0.80       # bba: part of the rows
SEVEN_NARROW_WIDTH = 0.30     # bba: run shorter than this part of the width
FOUR_STEM_MIN = 0.20          # bbba: part of the height, counted from the bottom
FOUR_STEM_WIDTH = 0.25        # bbba: run shorter than this part of the width


def runs_in_line(line, min_stroke=MIN_STROKE):
    """Lengths of the separate ink runs (255) in one row / column, in order."""
    ink = np.concatenate(([0], (line == 255).astype(np.int8), [0]))
    starts = np.flatnonzero(np.diff(ink) == 1)
    ends = np.flatnonzero(np.diff(ink) == -1)
    return [int(e - s) for s, e in zip(starts, ends) if e - s >= min_stroke]


def row_runs(img):
    """Run lengths of every row, top to bottom."""
    return [runs_in_line(img[y, :]) for y in range(img.shape[0])]


def longest_series(flags):
    """Length of the longest unbroken series of True."""
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def series_from_bottom(flags):
    """Length of the unbroken series of True counted from the last row up."""
    n = 0
    for f in reversed(flags):
        if not f:
            break
        n += 1
    return n


def digit_features(img):
    """The measurements used by classify_architect_digit (also for debugging)."""
    h, w = img.shape
    runs = row_runs(img)
    return {
        "w": w, "h": h,
        "middle_strokes": middle_strokes(img),
        "two_runs": sum(len(r) == 2 for r in runs) / h,
        "one_run_series": longest_series([len(r) == 1 for r in runs]) / h,
        "seven_narrow": sum(len(r) == 1 and r[0] < SEVEN_NARROW_WIDTH * w for r in runs) / h,
        "four_stem": series_from_bottom([len(r) == 1 and r[0] < FOUR_STEM_WIDTH * w for r in runs]) / h,
    }


def classify_architect_digit(img):
    """
    Classifies an Architect clue digit with the decision tree described above.
    img: binary digit crop (ink = 255, paper = 0).
    """
    f = digit_features(img)
    h, w = img.shape

    # a) 3 strokes on the middle vertical line: 2, 3, 5, 6, 8, 9
    if f["middle_strokes"] >= MIDDLE_STROKES_MIN:
        # aa) few rows with two runs: 2, 5
        if f["two_runs"] < TWO_RUNS_MIN:
            # aaa) long unbroken series of one-run rows: 2 (diagonal + bars), else 5
            return 2 if f["one_run_series"] >= ONE_RUN_SERIES_MIN else 5

        # ab) 3, 6, 8, 9 - by the holes
        holes = get_inner_black_components(img)
        if len(holes) == 0:
            return 3
        if len(holes) >= 2:
            return 8
        c = holes[0]
        cy = (c["y_min"] + c["y_max"]) / 2
        return 6 if cy > h * 0.5 else 9

    # b) fewer strokes on the middle vertical line: 0, 1, 4, 7
    # ba) narrow: 1
    if w < ONE_MAX_WIDTH:
        return 1

    # bba) almost every row is one narrow run (the diagonal of 7)
    if f["seven_narrow"] >= SEVEN_NARROW_MIN:
        return 7

    # bbba) narrow stem at the bottom: 4, else 0
    return 4 if f["four_stem"] >= FOUR_STEM_MIN else 0

def ocr_clue(rotated_img, clue):
    """Reads every digit of one clue and joins them: [1, 0] -> 10."""
    text = ""
    for d in clue.get("parts", [clue]):
        x, y, w, h = d["bbox"]
        crop = rotated_img[y:y+h, x:x+w]
        text += str(classify_architect_digit(crop))
    return int(text)

def ocr_top_digits(rotated_img, top_digits):
    return [ocr_clue(rotated_img, d) for d in sort_digits_top(top_digits)]

def ocr_left_digits(rotated_img, left_digits):
    return [ocr_clue(rotated_img, d) for d in sort_digits_left(left_digits)]