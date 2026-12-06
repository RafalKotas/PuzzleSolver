import cv2
import numpy as np
import os

from processors.common.ocr_digits_common import classify_digit_by_stats

def find_sudoku_cells(rotated_bin_img_cleaned, white_frame_rot,
                      min_size=200, max_size=275):
    """
    Detects 9x9 sudoku cells inside the rotated white frame.
    Returns list of dicts: { "bbox": (x, y, w, h), "center": (cx, cy) }
    """

    x_min = white_frame_rot["x_min"]
    y_min = white_frame_rot["y_min"]
    x_max = white_frame_rot["x_max"]
    y_max = white_frame_rot["y_max"]
    region = rotated_bin_img_cleaned[y_min:y_max, x_min:x_max]

    # invert → cells become white
    inv = cv2.bitwise_not(region)

    num, labels, stats, _ = cv2.connectedComponentsWithStats(inv)

    cells = []

    for i in range(1, num):
        x, y, w, h, area = stats[i]

        # filter by size
        if w < min_size or w > max_size:
            continue
        if h < min_size or h > max_size:
            continue

        # convert bbox back to global coords
        gx = x_min + x
        gy = y_min + y

        cells.append({
            "bbox": (gx, gy, w, h),
            "center": (gx + w // 2, gy + h // 2)
        })

    return cells

def fill_missing_lines(groups, expected_count=10):
    """
    Fills missing sudoku grid lines.
    groups: list of lists of positions (e.g. [[100], [200], [300]])
    Returns a list of positions (e.g. [100, 200, 300, 400, 500, ...]).
    """

    # flatten groups into single representative values (using median)
    vals = [int(np.median(g)) for g in groups]
    vals = sorted(vals)

    # if we already have 10 → OK
    if len(vals) >= expected_count:
        return vals

    # compute spacing between detected lines
    diffs = [vals[i+1] - vals[i] for i in range(len(vals)-1)]
    median_diff = np.median(diffs)

    # fill missing lines
    filled = [vals[0]]
    for i in range(len(vals)-1):
        filled.append(vals[i+1])

        gap = vals[i+1] - vals[i]
        missing = int(round(gap / median_diff)) - 1

        # insert missing lines inside the gap
        for m in range(missing):
            filled.append(vals[i] + int((m+1) * median_diff))

    # if still fewer than expected_count, extend at the end
    while len(filled) < expected_count:
        filled.append(filled[-1] + int(median_diff))

    return sorted(filled)


def sort_sudoku_cells(cells):
    """
    Sorts sudoku cells into 9 rows × 9 columns.
    Returns list of rows, each row is list of 9 cells.
    """

    # sort by Y
    cells_sorted = sorted(cells, key=lambda c: c["center"][1])

    rows = []
    row = []

    # heuristic: vertical gap between rows
    ys = [c["center"][1] for c in cells_sorted]
    avg_cell_h = np.mean([c["bbox"][3] for c in cells_sorted])
    row_gap = avg_cell_h * 0.6

    last_y = None

    for c in cells_sorted:
        cy = c["center"][1]

        if last_y is None:
            row = [c]
            last_y = cy
            continue

        if abs(cy - last_y) < row_gap:
            row.append(c)
        else:
            rows.append(row)
            row = [c]

        last_y = cy

    if row:
        rows.append(row)

    # sort each row by X
    for r in rows:
        r.sort(key=lambda c: c["center"][0])

    return rows

def pad_digit_to_square(digit_img, margin=5):
    """
    1. Adds black padding at the top and bottom (margin px).
    2. Expands the width to match the new height to form a square.
    Returns:
        padded_img,
        metadata dict containing padding info and original size.
    """

    orig_h, orig_w = digit_img.shape

    # --- vertical padding ---
    padded = cv2.copyMakeBorder(
        digit_img,
        margin, margin,  # top, bottom
        0, 0,            # left, right
        cv2.BORDER_CONSTANT,
        value=0
    )

    margin_top = margin
    margin_bottom = margin
    margin_left = 0
    margin_right = 0

    new_h, new_w = padded.shape

    # --- expand width to make the image square ---
    if new_w < new_h:
        diff = new_h - new_w
        left = diff // 2
        right = diff - left

        padded = cv2.copyMakeBorder(
            padded,
            0, 0,
            left, right,
            cv2.BORDER_CONSTANT,
            value=0
        )

        margin_left = left
        margin_right = right

    elif new_w > new_h:
        diff = new_w - new_h
        top = diff // 2
        bottom = diff - top

        padded = cv2.copyMakeBorder(
            padded,
            top, bottom,
            0, 0,
            cv2.BORDER_CONSTANT,
            value=0
        )

        margin_top += top
        margin_bottom += bottom

    metadata = {
        "orig_h": orig_h,
        "orig_w": orig_w,
        "margin_top": margin_top,
        "margin_bottom": margin_bottom,
        "margin_left": margin_left,
        "margin_right": margin_right,
    }

    return padded, metadata

def fill_digit_holes(digit_img, max_black_hole=60, max_dimension=35, margin=5):
    """
    Fills small black holes inside a white digit.
    Works by isolating the digit from the background.
    """

    h, w = digit_img.shape

    # --- 1. Add margin around digit ---
    padded = cv2.copyMakeBorder(
        digit_img, margin, margin, margin, margin,
        cv2.BORDER_CONSTANT, value=0
    )

    # --- 2. White mask (digit) ---
    white_mask = (padded == 255).astype(np.uint8)

    # --- 3. Black mask (candidate holes + background) ---
    black_mask = (padded == 0).astype(np.uint8)

    # --- 4. Remove background from black mask ---
    # Background = black pixels NOT touching any white pixel
    # Use dilation to expand digit region
    digit_region = cv2.dilate(white_mask, np.ones((5,5), np.uint8))

    # Holes = black pixels inside digit region
    holes_mask = black_mask & digit_region

    # --- 5. Connected components on holes only ---
    num, labels, stats, _ = cv2.connectedComponentsWithStats(holes_mask)

    # skip background (label 0)
    for i in range(1, num):
        x, y, bw, bh, area = stats[i]

        # small hole → fill it
        if area <= max_black_hole or bw <= max_dimension or bh <= max_dimension:
            padded[y:y+bh, x:x+bw] = 255

    # remove padding
    return padded[margin:margin+h, margin:margin+w]

def unpad_digit(clean_digit, meta):
    """
    Removes padding and restores the digit to its original size.
    """

    mt = meta["margin_top"]
    mb = meta["margin_bottom"]
    ml = meta["margin_left"]
    mr = meta["margin_right"]

    orig_h = meta["orig_h"]
    orig_w = meta["orig_w"]

    # extract the original region
    restored = clean_digit[mt:mt+orig_h, ml:ml+orig_w]

    return restored

def ocr_sudoku_digit(cell_img, white_threshold=3000):
    """
    OCR for sudoku digits using:
    1. white pixel threshold on the whole cell
    2. white connected component extraction
    3. digit classification
    """

    # --- 1. White threshold on the whole cell ---
    # Filters out empty cells and cells with only frame fragments
    white_total = np.sum(cell_img == 255)
    if white_total < white_threshold:
        return 0

    # --- 2. Extract white connected component (digit) ---
    digit_crop, dx, dy, dw, dh = extract_white_digit_component(cell_img)
    if digit_crop is None:
        return 0

    # --- 3. White threshold on the digit crop ---
    # (extra safety, but optional)
    white = np.sum(digit_crop == 255)
    if white < white_threshold:
        return 0

    # --- 4. OCR ---
    return classify_digit_by_stats(digit_crop, max_one_width=60, min_inner_area=350)

def extract_white_digit_component(cell_img):
    """
    Finds the largest white connected component inside the cell.
    Returns:
        digit_crop  – extracted digit (binary 0/255)
        dx, dy      – digit position inside the cell (offset)
        dw, dh      – digit size
    or None if no digit is found.
    """

    # white mask
    mask = (cell_img == 255).astype(np.uint8)

    num, labels, stats, _ = cv2.connectedComponentsWithStats(mask)

    if num <= 1:
        return None, None, None, None, None

    # find the largest component (skip background 0)
    best_i = None
    best_area = 0

    for i in range(1, num):
        x, y, w, h, area = stats[i]
        if area > best_area:
            best_area = area
            best_i = i

    if best_i is None:
        return None, None, None, None, None

    x, y, w, h, area = stats[best_i]

    digit_crop = cell_img[y:y+h, x:x+w]

    dx = x
    dy = y
    dw = w
    dh = h

    return digit_crop, dx, dy, dw, dh

def disconnect_diagonal_connections(mask):
    """
    Removes diagonal (corner) connections, leaving only 4-connectivity.
    mask: 0/1
    """

    # kernel that removes diagonal connections
    # acts like a filter: if a pixel is connected only by a corner, it gets disconnected
    kernel = np.array([[0,1,0],
                       [1,1,1],
                       [0,1,0]], dtype=np.uint8)

    # erosion removes diagonal touches
    filtered = cv2.erode(mask, kernel, iterations=1)

    return filtered

def extract_sudoku_board(rotated_bin_img_cleaned, rows, output_dir):
    board = []

    dbg_dir = os.path.join(output_dir, "sudoku_cells")
    os.makedirs(dbg_dir, exist_ok=True)

    for r_idx, row in enumerate(rows):
        row_vals = []
        for c_idx, cell in enumerate(row):
            x, y, w, h = cell["bbox"]
            crop = rotated_bin_img_cleaned[y:y+h, x:x+w]

            # save debug crop
            cv2.imwrite(os.path.join(dbg_dir, f"r{r_idx}_c{c_idx}.png"), crop)

            digit = ocr_sudoku_digit(crop, 2800)
            row_vals.append(digit)

        board.append(row_vals)

    return board

def group_positions(values, max_diff=5):
    """
    Groups sorted positions into clusters where consecutive values differ <= max_diff.
    Returns list of groups, each group is a list of ints.
    """
    values = sorted(values)
    groups = []
    current = [values[0]]

    for v in values[1:]:
        if abs(v - current[-1]) <= max_diff:
            current.append(v)
        else:
            groups.append(current)
            current = [v]

    groups.append(current)
    return groups
