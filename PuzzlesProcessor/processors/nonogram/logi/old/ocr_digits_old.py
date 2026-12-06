import cv2
import os

DIGIT_MIN_WIDTH = 12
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

def detect_digit_components_rows(row_img,
                            min_width=DIGIT_MIN_WIDTH, max_width=DIGIT_MAX_WIDTH,
                            min_height=DIGIT_MIN_HEIGHT, max_height=DIGIT_MAX_HEIGHT):
    components = detect_digit_components(row_img,
                            min_width, max_width,
                            min_height, max_height)
    components.sort(key=lambda c: c[0])  # sort by X
    return components

def detect_digit_components_columns(col_img,
                            min_width=DIGIT_MIN_WIDTH, max_width=DIGIT_MAX_WIDTH,
                            min_height=DIGIT_MIN_HEIGHT, max_height=DIGIT_MAX_HEIGHT):
    components = detect_digit_components(col_img,
                            min_width, max_width,
                            min_height, max_height)
    components.sort(key=lambda c: c[1])  # sort by Y
    return components


def compute_digit_centroid(x, y, w, h):
    cx = x + w // 2
    cy = y + h // 2
    return cx, cy

def group_digits_into_numbers_by_x(components, x_tolerance=40):
    """
        Groups components into numbers in a row.
        components – lista (x, y, w, h)
        gap_tolerance – maximum gap between digits of a single number
    """

    if not components:
        return[]

    numbers = []
    current = [components[0]]
    prev_cx, _ = compute_digit_centroid(*components[0])

    for comp in components[1:]:
        cx, _ = compute_digit_centroid(*comp)
        if abs(cx - prev_cx) <= x_tolerance:
            current.append(comp)
        else:
            current.sort(key=lambda c: c[0])
            numbers.append(current)
            current = [comp]
        prev_cx = cx

    current.sort(key=lambda c: c[0])
    numbers.append(current)
    return numbers


def group_digits_into_numbers_by_y(components, y_tolerance=5):
    if not components:
        return []

    numbers = []
    current = [components[0]]
    _, prev_cy = compute_digit_centroid(*components[0])

    for comp in components[1:]:
        _, cy = compute_digit_centroid(*comp)
        if abs(cy - prev_cy) <= y_tolerance:
            current.append(comp)
        else:
            current.sort(key=lambda c: c[0])
            numbers.append(current)
            current = [comp]
        prev_cy = cy

    current.sort(key=lambda c: c[0])
    numbers.append(current)
    return numbers


def save_grouped_digits(col_img, col_dir, numbers):
    """Saves grouped numbers as separate files."""
    out = []
    for num_idx, comps in enumerate(numbers):
        num_dir = os.path.join(col_dir, "digits", f"number_{num_idx}")
        os.makedirs(num_dir, exist_ok=True)
        paths = []
        for digit_idx, (x, y, w, h) in enumerate(comps):
            crop = col_img[y:y+h, x:x+w]
            path = os.path.join(num_dir, f"digit_{digit_idx}.png")
            cv2.imwrite(path, crop)
            paths.append(path)
        out.append(paths)
    return out

import numpy as np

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

    # 1 → width
    if w < 20:
        return 1

    # 7 → white lines at the top
    if count_top_white_lines(img, 5, 0.9) >= 3:
        return 7

    # 2 → white lines at the bottom
    if count_bottom_white_lines(img, 7, 0.9) >= 3:
        return 2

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

        # 0 → one large eyelet with a height > half the image
        if comp["height"] > h * 0.5:
            return 0

        # center of the circle like shaped area
        cy = (comp["y_min"] + comp["y_max"]) / 2

        # 6 → circle like shaped area under middle of the image
        if cy > h * 0.5:
            return 6

        # 9 → circle like shaped area over middle of the image
        return 9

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

def classify_number(digit_paths):
    value = 0
    for p in digit_paths:
        img = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
        d = classify_digit_by_stats(img)
        value = value * 10 + d
    return value

