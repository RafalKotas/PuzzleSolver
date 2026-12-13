import cv2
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
# Digit classification (rules on ink runs in rows and columns)
# ---------------------------------------------------------------------------
# Ink = 255 ("white" in the debug images), paper = 0. A "run" is a continuous piece of
# ink in one pixel row, at least ROW_MIN_RUN px long. The digit is retouched first
# (clean_digit). The rules are checked in this order, the first one that fits decides:
#
# 1, 4   full-height columns: >= FULL_COLS_MIN columns with > FULL_COL_INK of the height
#        in ink (the stem of 1 / the vertical stroke of 4; no other digit has them)
#          rows with >= 2 runs >= ONE_FOUR_MULTI of the height -> 4, else 1
# 2, 7   lower part (from LOW_START of the height down): >= TWO_SEVEN_MIN of its rows have
#        exactly one THICK_RUN-px-or-wider run (diagonal / bottom bar; thin extras such as
#        a teardrop are allowed)
#          top TOP_ARC of the height: >= TWO_ARC_MIN of its rows with 2 runs (the arc of 2)
#          -> 2, else 7 (bar or diagonal only, also a 7 without its top bar)
# 5, 6   top TOP_ARC of the height has a row with one run ending at most LEFT_ONLY_X of the
#        width from the left (the left stroke of 5 / 6, nothing on the right)
#          top SIX_ARC of the height: >= SIX_ARC_MIN of its rows with 2 runs (the arc of 6)
#          -> 6, else 5 (also a 6 whose lower loop is not closed)
# 0 3 8 9  TEMPORARY, by the holes: 2 -> 8, 1 -> 0 (hole higher than ZERO_HOLE_MIN of the
#        height) / 9, none -> 3

ROW_MIN_RUN = 3               # px: shorter pieces of ink in a row (bumps on an edge) are ignored
FULL_COL_INK = 0.90           # 1 / 4: part of the height a column must have in ink
FULL_COLS_MIN = 4             # 1 / 4: number of such columns (measured: 4 -> 6, 1 -> 9, others <= 1)
ONE_FOUR_MULTI = 0.25         # 4 vs 1: rows with >= 2 runs (measured: 4 -> 0.41-0.49, 1 -> 0.10)
LOW_START = 0.45              # 2 / 7: lower part starts here (below the arc of 2)
THICK_RUN = 6                 # 2 / 7: px, a "thick" run (the diagonal of 2 narrows to 7 px near the bottom)
TWO_SEVEN_MIN = 0.80          # 2 / 7: part of the lower rows (2, 7: 0.86-1.0; others <= 0.71)
TOP_ARC = 0.35                # 2 vs 7 and 5 / 6: top part of the height
TWO_ARC_MIN = 0.55            # 2 vs 7: rows with 2 runs in the top part (2: 0.65-0.88, 7: 0.0)
LEFT_ONLY_X = 0.35            # 5 / 6: the single run ends at most here (part of the width)
SIX_ARC = 0.25                # 6 vs 5: top part with the arc of 6
SIX_ARC_MIN = 0.20            # 6 vs 5: rows with 2 runs there (test crops 6: 0.61-0.79, 5: 0.0;
                              # real 6s go lower, 5 has none: bar + left stroke are single runs)
ZERO_HOLE_MIN = 0.55          # 0 vs 9 (temporary): hole height, part of the digit height


def runs_in_line(line, min_stroke=MIN_STROKE):
    """(start, end) of the separate ink runs (255) in one row / column, in order."""
    ink = np.concatenate(([0], (line == 255).astype(np.int8), [0]))
    starts = np.flatnonzero(np.diff(ink) == 1)
    ends = np.flatnonzero(np.diff(ink) == -1)
    return [(int(s), int(e)) for s, e in zip(starts, ends) if e - s >= min_stroke]


def row_runs(img, min_stroke=ROW_MIN_RUN):
    """Runs (start, end) of every row, top to bottom."""
    return [runs_in_line(img[y, :], min_stroke) for y in range(img.shape[0])]


def share(rows, test):
    """Part of the rows for which test(runs) is true (0 for no rows)."""
    return sum(1 for r in rows if test(r)) / len(rows) if rows else 0.0


def digit_features(img):
    """The measurements used by classify_architect_digit (img already retouched)."""
    h, w = img.shape
    rows = row_runs(img)
    top_arc = rows[:max(1, int(round(h * TOP_ARC)))]
    six_arc = rows[:max(1, int(round(h * SIX_ARC)))]
    low = rows[int(h * LOW_START):]
    holes = get_inner_black_components(img)
    return {
        "w": w, "h": h,
        "full_cols": int(sum((img[:, x] == 255).sum() > FULL_COL_INK * h for x in range(w))),
        "multi_rows": share(rows, lambda r: len(r) >= 2),
        "one_thick_low": share(low, lambda r: sum(e - s >= THICK_RUN for s, e in r) == 1),
        "two_top_arc": share(top_arc, lambda r: len(r) == 2),
        "left_only": any(len(r) == 1 and r[0][1] <= LEFT_ONLY_X * w for r in top_arc),
        "two_six_arc": share(six_arc, lambda r: len(r) == 2),
        "holes": len(holes),
        "hole_h": holes[0]["height"] / h if len(holes) == 1 else None,
    }


NOISE_MAX_AREA = 100           # px: separate ink pieces smaller than this are noise -> erased
HOLE_FILL_MAX_AREA = 20        # px: closed paper pockets inside the ink smaller than this -> filled
ROW_SHORT_INK = 3              # px: ink pieces in a row this short or shorter are erased
ROW_SHORT_GAP = 3              # px: gaps in a row this short or shorter BETWEEN two ink pieces
                               #     are filled (gaps at the row ends are left alone)


def smooth_rows(img, short_ink=ROW_SHORT_INK, short_gap=ROW_SHORT_GAP):
    """
    Row by row (ink = 255):
      1. ink pieces of at most short_ink px are erased (frayed edges, e.g. 2 px stubs
         under the bottom bar of 2),
      2. paper gaps of at most short_gap px between two ink pieces are filled
         (a bar torn into pieces by the scan becomes one piece again).
    Gaps at the start / end of a row are not filled, so the outline is not widened.
    Then empty rows / columns at the edges are cut off (the crop shrinks).
    """
    out = img.copy()
    for y in range(out.shape[0]):
        row = out[y]
        ink = np.concatenate(([0], (row == 255).astype(np.int8), [0]))
        d = np.diff(ink)
        starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        keep = [(a, b) for a, b in zip(starts, ends) if b - a > short_ink]
        for a, b in zip(starts, ends):
            if b - a <= short_ink:
                row[a:b] = 0
        for (a0, b0), (a1, b1) in zip(keep, keep[1:]):
            if a1 - b0 <= short_gap:
                row[b0:a1] = 255
    ys, xs = np.nonzero(out == 255)
    if len(ys) == 0:
        return img.copy()
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def remove_small_pieces(img, noise_max=NOISE_MAX_AREA):
    """Erases ink pieces (8-connected) smaller than noise_max px; the largest one is always kept."""
    out = img.copy()
    n, labels, stats, _ = cv2.connectedComponentsWithStats((out == 255).astype(np.uint8), connectivity=8)
    if n > 2:
        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        for i in range(1, n):
            if i != largest and stats[i, cv2.CC_STAT_AREA] < noise_max:
                out[labels == i] = 0
    return out


def crop_to_ink(img):
    """Cuts off empty rows / columns at the edges (returns the input if there is no ink)."""
    ys, xs = np.nonzero(img == 255)
    if len(ys) == 0:
        return img
    return img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def clean_digit(img, noise_max=NOISE_MAX_AREA, hole_max=HOLE_FILL_MAX_AREA):
    """
    Retouches a digit crop before it is measured (ink = 255, paper = 0):
      1. ink pieces (8-connected) smaller than noise_max px are erased - specks, e.g.
         inside the oval of 0 (they add a stroke on the middle line, a run in a row);
         the largest piece is always kept,
      2. paper pockets (4-connected) not touching the crop border and smaller than
         hole_max px are filled - pinholes in the strokes (they split a run in two).
         Real holes of 0 6 8 9 are much bigger, so they stay,
      3. smooth_rows: short ink stubs (<= 3 px) erased and short gaps (<= 3 px) between
         ink pieces filled in every row, empty edge rows / columns cut off,
      4. small pieces removed once more: erasing the stubs can cut off a piece hanging on
         a thin neck (e.g. a tail under the bottom bar of 2); then cropped again.
    Returns a new image (possibly smaller); the input is not changed.
    """
    out = remove_small_pieces(img, noise_max)

    h, w = out.shape
    paper = (out == 0).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(paper, connectivity=4)
    for i in range(1, n):
        x, y, cw, ch, area = stats[i]
        touches_border = x == 0 or y == 0 or x + cw == w or y + ch == h
        if not touches_border and area < hole_max:
            out[labels == i] = 255
    out = smooth_rows(out)
    return crop_to_ink(remove_small_pieces(out, noise_max))


def classify_architect_digit(img):
    """
    Classifies an Architect clue digit with the rules described above.
    img: binary digit crop (ink = 255, paper = 0); it is retouched first (clean_digit).
    """
    f = digit_features(clean_digit(img))

    # 1, 4: full-height stroke
    if f["full_cols"] >= FULL_COLS_MIN:
        return 4 if f["multi_rows"] >= ONE_FOUR_MULTI else 1

    # 2, 7: one thick run per row in the lower part
    if f["one_thick_low"] >= TWO_SEVEN_MIN:
        return 2 if f["two_top_arc"] >= TWO_ARC_MIN else 7

    # 5, 6: only a left stroke somewhere in the top part
    if f["left_only"]:
        return 6 if f["two_six_arc"] >= SIX_ARC_MIN else 5

    # 0, 3, 8, 9: TEMPORARY - by the holes
    if f["holes"] >= 2:
        return 8
    if f["holes"] == 1:
        return 0 if f["hole_h"] > ZERO_HOLE_MIN else 9
    return 3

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