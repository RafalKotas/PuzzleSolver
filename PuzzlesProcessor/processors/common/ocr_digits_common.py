import numpy as np
import cv2

from processors.common.ocr_two import has_two_diagonal

# four_rule="columns_not_8": a digit with two inner holes, each at least this part of its box,
# is an 8, not a 4 (8: ~0.10 and ~0.15; 4: one hole ~0.10), even with 3 full columns on the right.
EIGHT_MIN_HOLE_SHARE = 0.08

def recognize_filename_digits(region_bin, digits_sorted, prefix, max_one_width=22, two_rule="bottom",
                              four_rule="columns"):
    """
    Recognizes filename digits (excluding the leading letter: 'w'/'a'/'p').
    Returns the filename string, e.g. '06133'.
    max_one_width: a digit narrower than this (px) is 1 (see classify_digit_by_stats);
    the default 22 keeps the old behaviour for the puzzles that do not pass it.
    two_rule, four_rule: how a 2 / a 4 is recognized (see classify_digit_by_stats);
    the defaults keep the old behaviour.
    """

    result = ""

    for i, d in enumerate(digits_sorted):
        x, y, w, h = d["bbox"]
        crop = region_bin[y:y+h, x:x+w]

        digit = classify_digit_by_stats(crop, max_one_width=max_one_width, two_rule=two_rule,
                                        four_rule=four_rule)
        result += str(digit)

    return prefix + result

# --- helpers ---

def white_coverage(img):
    # img is binary: 0 = black, 255 = white
    white = np.count_nonzero(img > 128)
    total = img.size
    return white / total

def count_top_white_lines(img, rows=5, threshold=0.9):
    """
    Counts how many of the top 'rows' rows are mostly white.
    Useful for detecting digits with strong top strokes (e.g., 7).
    """
    h, w = img.shape
    count = 0
    for i in range(rows):
        row = img[i, :]
        white_ratio = np.sum(row == 255) / w
        if white_ratio > threshold:
            count += 1
    return count

def count_bottom_white_lines(img, rows=7, threshold=0.9):
    """
    Counts how many of the bottom 'rows' rows are mostly white.
    Helps distinguish digits with strong bottom strokes (e.g., 2).
    """
    h, w = img.shape
    count = 0
    for i in range(rows):
        row = img[h - 1 - i, :]
        white_ratio = np.sum(row == 255) / w
        if white_ratio > threshold:
            count += 1
    return count

def count_white_columns_in_right_half(img, threshold=0.9):
    """
    Counts white columns in the right half of the digit.
    Useful for detecting digits like 4.
    """
    h, w = img.shape
    half = img[:, w // 2:]
    count = 0
    for col in range(half.shape[1]):
        white_ratio = np.sum(half[:, col] == 255) / h
        if white_ratio > threshold:
            count += 1
    return count

def get_inner_black_components(img, min_inner_area=60):
    """
    Detects inner black components (holes) inside a digit.
    Used to distinguish digits like 0, 6, 8, 9.
    """
    h, w = img.shape

    # digit mask (white = 1)
    digit_mask = (img == 255).astype(np.uint8)

    # flood-fill only the background, without entering the digit
    ff_img = img.copy()
    ff_mask = np.zeros((h+2, w+2), np.uint8)

    # flood-fill background from corners
    for start_x, start_y in [(0,0), (w-1,0), (0,h-1), (w-1,h-1)]:
        if digit_mask[start_y, start_x] == 0:  # tło
            cv2.floodFill(ff_img, ff_mask, (start_x, start_y), 128)

    # now:
    # 128 = background
    # 255 = digit
    # 0   = inner holes + noise

    inner_black = (ff_img == 0).astype(np.uint8)

    num, labels, stats, _ = cv2.connectedComponentsWithStats(inner_black)

    comps = []
    for i in range(1, num):
        x, y, w2, h2, area = stats[i]

        # FILTER 1: ignore very small components (noise)
        if area < min_inner_area:
            continue

        # FILTER 2: ignore components touching the crop border
        if x == 0 or y == 0 or (x + w2) == w or (y + h2) == h:
            continue

        # FILTER 3: component must be surrounded by digit pixels
        pad = 1
        x0 = max(0, x - pad)
        y0 = max(0, y - pad)
        x1 = min(w, x + w2 + pad)
        y1 = min(h, y + h2 + pad)

        region = digit_mask[y0:y1, x0:x1]
        if np.sum(region == 1) == 0:
            continue

        # valid inner hole
        comps.append({
            "x_min": x,
            "y_min": y,
            "x_max": x + w2,
            "y_max": y + h2,
            "width": w2,
            "height": h2,
            "area": area
        })

    return comps

def calculate_black_hole_coverage(comp):
    """
    Liczy procent czarnych pikseli w bounding boxie dziury.
    comp: dict z get_inner_black_components
    """
    area = comp["area"]
    bw = comp["width"]
    bh = comp["height"]

    bbox_pixels = bw * bh
    if bbox_pixels == 0:
        return 0.0

    return (area / bbox_pixels) * 100.0


def distinguish_3_5(img):
    """
    Distinguishes digit 3 from 5 by analyzing white components
    in the right half of the digit.
    """
    h, w = img.shape
    right = img[:, w//2:] if w >= 2 else img.copy()

    mask = (right == 255).astype(np.uint8) * 255
    mask = np.ascontiguousarray(mask)

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    white_components = num_labels - 1  # ignore background

    return 5 if white_components == 2 else 3


# --- main OCR ---

def has_two_big_holes(img, min_inner_area=60, min_share=EIGHT_MIN_HOLE_SHARE):
    """Two inner holes, each at least min_share of the digit box (w x h): the two loops of an 8."""
    h, w = img.shape
    holes = get_inner_black_components(img, min_inner_area)
    return sum(1 for c in holes if c["area"] >= min_share * w * h) >= 2


def classify_digit_by_stats(img, max_one_width=22, min_inner_area=60, two_rule="bottom",
                            four_rule="columns"):
    """
    Classifies a digit using simple geometric and statistical heuristics.
    Works well for logiMix filename digits.

    two_rule - how a 2 is recognized:
      "bottom"   (old rule) 3 of the bottom 7 rows are ink across >= 80 % of the width;
                 also fits a bold 3 / 5, whose rounded bottom is that wide a few px above
                 the bottom (piramids 2026/02/50_1: p06133 read as p06123),
      "diagonal" the diagonal stroke of a 2, rising from its bottom bar to the right
                 (ocr_two.has_two_diagonal).
    four_rule - how a 4 is recognized:
      "columns"       (old rule) at least 3 full-height ink columns in the right half;
                      also fits an 8 with a straight right side (piramids 2023/01/50_2:
                      p05178 read as p05174),
      "columns_not_8" the same, but not for a digit with two big inner holes
                      (has_two_big_holes) - that goes on to the holes test and is an 8.
    """
    h, w = img.shape

    # 1 → narrow width
    if w < max_one_width:
        return 1

    # 7 → strong white lines at the top + low white coverage
    if count_top_white_lines(img, 5, 0.8) >= 2 and white_coverage(img) < 0.435:
        return 7

    # 2 → "diagonal": the diagonal stroke above the bottom bar,
    #     "bottom": strong white lines at the bottom (old rule)
    if two_rule == "diagonal":
        if has_two_diagonal(img):
            return 2
    elif count_bottom_white_lines(img, 7, 0.8) >= 3:
        return 2

    # 4 → white columns in the right half ("columns_not_8": unless it has the two loops of an 8)
    if count_white_columns_in_right_half(img, 0.9) >= 3:
        if four_rule != "columns_not_8" or not has_two_big_holes(img, min_inner_area):
            return 4

    # 8 → two inner holes
    inner_components = get_inner_black_components(img, min_inner_area)
    inner = len(inner_components)
    if inner == 2:
        return 8

    if inner == 1:
        black_hole = inner_components[0]
        coverage = calculate_black_hole_coverage(black_hole)

        if coverage < 60 or count_white_columns_in_right_half(img, 0.9) >= 3:
            return 4
        else:
            # 0 → one large hole
            if black_hole["height"] > h * 0.5:
                return 0

            cy = (black_hole["y_min"] + black_hole["y_max"]) / 2

            # 6 → hole below center
            if cy > h * 0.5:
                return 6

            # 9 → hole above center
            return 9



    # 3 vs 5 → analyze white components in the right half
    return distinguish_3_5(img)