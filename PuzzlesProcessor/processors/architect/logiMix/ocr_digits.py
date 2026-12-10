import numpy as np
from processors.common.ocr_digits_common import (
    count_top_white_lines,
    count_bottom_white_lines,
    count_white_columns_in_right_half,
    get_inner_black_components,
    distinguish_3_5
)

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

# Rows of the digit (fractions of its height) where 6 has only its left stroke
# (between the top arc and the lower loop), while 0 has both sides.
SIX_BAND = (0.2, 0.3)
# Part of those rows that must have exactly one ink run to call the digit 6.
SIX_MIN_SINGLE = 0.5

def is_six_by_single_stroke(img, band=SIX_BAND, min_single=SIX_MIN_SINGLE):
    """
    6 vs 0 (both have one hole): in the rows at 20-30% of the height a 6 has only
    one ink run (its left stroke), a 0 has two (left and right side of the oval).
    True if at least min_single of those rows have exactly one run.
    """
    h, w = img.shape
    y0 = int(h * band[0])
    y1 = max(y0 + 1, int(round(h * band[1])))
    rows = range(y0, y1)
    single = sum(1 for y in rows if count_strokes_in_column(img[y, :]) == 1)
    return single >= min_single * len(rows)

def classify_architect_digit(img):
    """
    Classifies an Architect digit using heuristic rules.
    img: binary digit crop (0 = black, 255 = white)
    """

    h, w = img.shape

    # 1 → very narrow digit
    if w < 35:
        return 1

    # 7 → strong white horizontal lines at the top
    if count_top_white_lines(img, rows=5, threshold=0.85) >= 4:
        return 7

    # 2 → strong white horizontal lines at the bottom
    if count_bottom_white_lines(img, rows=6, threshold=0.85) >= 3:
        return 2

    # inner holes (black components inside the digit, area >= 60)
    inner = get_inner_black_components(img)
    n_inner = len(inner)

    # 8 → two holes
    if n_inner == 2:
        return 8

    # 0, 6, 9 → one hole
    if n_inner == 1:
        # 4 → vertical white columns on the right side
        if count_white_columns_in_right_half(img, threshold=0.85) >= 3:
            return 4

        comp = inner[0]
        cy = (comp["y_min"] + comp["y_max"]) / 2

        # 6 → only one stroke (the left one) at 20-30% of the height; checked before
        #     the "large hole" rule, because the lower loop of 6 is often > 45% high
        if is_six_by_single_stroke(img):
            return 6

        # 0 → large hole
        if comp["height"] > h * 0.45:
            return 0

        # 6 → hole located lower
        if cy > h * 0.5:
            return 6

        # 9 → hole located higher
        return 9

    # 7 → a vertical line through the middle crosses at most 2 strokes
    #     (top bar + diagonal); 3 and 5 have 3 (top, middle, bottom)
    if middle_strokes(img) <= 2:
        return 7

    # 3 vs 5 → special heuristic (right part of img, 1 or 2 white components)
    return distinguish_3_5(img)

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