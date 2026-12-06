import cv2
import numpy as np

DIGIT_MIN_WIDTH = 8
DIGIT_MAX_WIDTH = 30
DIGIT_MIN_HEIGHT = 40
DIGIT_MAX_HEIGHT = 60

def detect_digit_components(img,
                            min_width=DIGIT_MIN_WIDTH, max_width=DIGIT_MAX_WIDTH,
                            min_height=DIGIT_MIN_HEIGHT, max_height=DIGIT_MAX_HEIGHT):
    """Detects the components of digits in a column."""
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(img)

    components = []
    for i in range(1, num_labels):  # ignore the background
        x, y, w_, h_, area = stats[i]
        if (min_width <= w_ <= max_width) and (min_height <= h_ <= max_height):
            components.append((x, y, w_, h_))

    return components

def group_digits_into_numbers(components, axis, tolerance):
    """
        Groups digit components (x, y, w, h) into numbers.

        axis="y" – numbers are stacked vertically (column clues):
                   digits of one number have centers at a similar Y.
        axis="x" – numbers lie side by side (row clues):
                   digits of one number have centers at a similar X.

        tolerance – max distance between centers of consecutive digits of one number.
        Digits inside each number are sorted left → right.
    """
    i = 0 if axis == "x" else 1          # index of x or y in (x, y, w, h)
    components = sorted(components, key=lambda c: c[i])

    numbers = []
    current = []
    prev_center = None

    for comp in components:
        center = comp[i] + comp[i + 2] // 2
        if current and abs(center - prev_center) > tolerance:
            numbers.append(sorted(current, key=lambda c: c[0]))
            current = []
        current.append(comp)
        prev_center = center

    if current:
        numbers.append(sorted(current, key=lambda c: c[0]))
    return numbers


def crop_digits(img, numbers):
    """numbers – output of group_digits_into_numbers. Returns a list of digit images per number."""
    return [[img[y:y + h, x:x + w] for (x, y, w, h) in comps] for comps in numbers]


def count_top_white_lines(img, max_lines=5, white_threshold=0.9):
    """
        Counts how many of the first max_lines rows have white pixels > white_threshold.
        Assuming white = 255.
    """
    h, w = img.shape
    lines = min(max_lines, h)
    count = 0

    for i in range(lines):
        row = img[i, :]
        white_ratio = np.count_nonzero(row == 255) / float(w)
        if white_ratio > white_threshold:
            count += 1

    return count

def count_bottom_white_lines(img, max_lines=5, white_threshold=0.9):
    """
        Counts how many of the last max_lines rows have white pixels > white_threshold.
        Assuming white = 255.
    """
    h, w = img.shape
    lines = min(max_lines, h)
    count = 0

    for i in range(1, lines+1):
        row = img[-i, :]
        white_ratio = np.count_nonzero(row == 255) / float(w)
        if white_ratio > white_threshold:
            count += 1

    return count

def count_white_columns_in_right_half(img, white_threshold=0.9):
    """
        Counts how many columns in the right half of the image have white pixel coverage greater than white_threshold.
    """
    h, w = img.shape
    start = w // 2  # half width
    count = 0

    for x in range(start, w):
        col = img[:, x]
        white_ratio = np.count_nonzero(col == 255) / float(h)
        if white_ratio > white_threshold:
            count += 1

    return count

def black_coverage_middle_left(img, width_ratio=0.3, height_ratio=0.35):
    """
        Returns the coverage of black pixels in the center-left part of the digit.
        width_ratio – how much width from the left we take (e.g., 0.3 = 30%)
        height_ratio – how much height from the center to the top and bottom (e.g., 0.4 = 40%)
    """
    h, w = img.shape

    # left part
    w_end = int(w * width_ratio)

    # vertical middle part
    h_mid = h // 2
    h_start = int(h_mid - h * height_ratio / 2)
    h_end = int(h_mid + h * height_ratio / 2)

    h_start = max(0, h_start)
    h_end = min(h, h_end)

    region = img[h_start:h_end, :w_end]

    black_ratio = np.count_nonzero(region == 0) / float(region.size)
    return black_ratio

def get_inner_black_components(img, min_area=40):
    """
        Returns a list of internal black components (connected components), along with their bounding boxes and areas.
    """
    h, w = img.shape
    bin_img = (img == 0).astype(np.uint8)

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        bin_img, connectivity=8
    )

    inner_components = []

    for i in range(1, num_labels):  # ignore the background
        x, y, w_, h_, area = stats[i]

        if area < min_area:
            continue

        x_min = x
        y_min = y
        x_max = x + w_ - 1
        y_max = y + h_ - 1

        touches_border = (
            x_min <= 0 or
            y_min <= 0 or
            x_max >= w - 1 or
            y_max >= h - 1
        )

        if not touches_border:
            inner_components.append({
                "x_min": x_min,
                "x_max": x_max,
                "y_min": y_min,
                "y_max": y_max,
                "width": w_,
                "height": h_,
                "area": area
            })

    return inner_components



# --- image features based OCR ---

def classify_digit_by_stats(img):
    h, w = img.shape

    # 1 → narrow; any other narrow shape is a fragment (piece of a cut digit or grid line)
    if w < 20 and is_one_shape(img):
        return 1

    # 4 → white columns in the right half
    if count_white_columns_in_right_half(img, 0.9) >= 3:
        return 4

    # 8 → two inner black areas (circle like shaped)
    inner_components = get_inner_black_components(img)
    inner = len(inner_components)
    if inner == 2:
        return 8

    if inner == 1:
        comp = inner_components[0]

        # 0 → one large eyelet that starts near the top
        #     (6 has its eyelet in the lower half, 9 has a smaller eyelet)
        if comp["y_min"] < h * 0.25 and comp["height"] > h * 0.5:
            return 0

        # center of the circle like shaped area
        cy = (comp["y_min"] + comp["y_max"]) / 2

        # 6 → circle like shaped area under middle of the image
        if cy > h * 0.5:
            return 6

        # 9 → circle like shaped area over middle of the image
        return 9

    # 7 → white lines at the top
    if count_top_white_lines(img, 5, 0.9) >= 3:
        return 7

    # 2 → white lines at the bottom
    if count_bottom_white_lines(img, 7, 0.9) >= 3:     # was 0.9
        return 2

    # --- 3 vs 5: percentage of white pixels in the left-center part ---
    left_w = int(w * 0.30)
    top_h = int(h * 0.30)
    bottom_h = int(h * 0.70)

    region = img[top_h:bottom_h, :left_w]

    white = np.sum(region == 255)
    total = region.size
    white_ratio = white / total

    # 3 → almost no white pixels (< 20%)
    if white_ratio < 0.20:
        return 3

    # 5 → a lot of white pixels
    return 5

def is_one_shape(img, width_ratio=0.25, height_ratio=0.6):
    """
        '1' in this font: a flag at the top-left and the stem on the right,
        so the bottom-left corner (left 25% × bottom 60%) has no white pixels.
        Fragments of cut digits and grid lines have white pixels there.
    """
    h, w = img.shape
    corner = img[h - int(round(h * height_ratio)):, :max(1, int(round(w * width_ratio)))]
    return not np.any(corner == 255)

def classify_number(digit_images):
    """Digit images (left → right) -> int, e.g. [img_1, img_2] -> 12."""
    value = 0
    for img in digit_images:
        value = value * 10 + classify_digit_by_stats(img)
    return value
