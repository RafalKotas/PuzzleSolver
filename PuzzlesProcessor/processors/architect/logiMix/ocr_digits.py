from processors.common.ocr_digits_common import (
    count_top_white_lines,
    count_bottom_white_lines,
    count_white_columns_in_right_half,
    get_inner_black_components,
    distinguish_3_5
)

# 6 -> min_w=25, max_w=60, min_h=90, max_h=100
# others -> min_w=20, max_w=45, min_h=70, max_h=80
def filter_digit_components(components, min_w=20, max_w=60, min_h=70, max_h=100):
    digits = []
    for comp in components:
        x, y, w, h = comp["bbox"]
        if min_w <= w <= max_w and min_h <= h <= max_h:
            digits.append(comp)
    return digits

def split_digits(digits, region_left, region_top):
    top_digits = []
    left_digits = []

    for d in digits:
        x, y, w, h = d["bbox"]

        if y < region_top:
            top_digits.append(d)
        elif x < region_left:
            left_digits.append(d)

    return top_digits, left_digits

def sort_digits_top(digits):
    return sorted(digits, key=lambda d: d["bbox"][0])

def sort_digits_left(digits):
    return sorted(digits, key=lambda d: d["bbox"][1])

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

        # 0 → large hole
        if comp["height"] > h * 0.45:
            return 0

        # 6 → hole located lower
        if cy > h * 0.5:
            return 6

        # 9 → hole located higher
        return 9

    # 3 vs 5 → special heuristic (right part of img, 1 or 2 white components)
    return distinguish_3_5(img)

def ocr_top_digits(rotated_img, top_digits):
    sorted_top = sort_digits_top(top_digits)
    values = []

    for d in sorted_top:
        x, y, w, h = d["bbox"]
        crop = rotated_img[y:y+h, x:x+w]
        val = classify_architect_digit(crop)
        values.append(int(val))

    return values

def ocr_left_digits(rotated_img, left_digits):
    sorted_left = sort_digits_left(left_digits)
    values = []

    for d in sorted_left:
        x, y, w, h = d["bbox"]
        crop = rotated_img[y:y+h, x:x+w]
        val = classify_architect_digit(crop)
        values.append(int(val))

    return values