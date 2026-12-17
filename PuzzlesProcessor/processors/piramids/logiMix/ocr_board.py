import cv2
import numpy as np
from processors.common.ocr_digits_common import classify_digit_by_stats

def find_grid_cells(rotated_img, white_frame_rot, min_size=150, max_size=250):
    """
    Detects grid cells inside the puzzle frame.
    rotated_img: binary image (0/255)
    white_frame_rot: dict with x_min, x_max, y_min, y_max
    """

    x_min = white_frame_rot["x_min"]
    x_max = white_frame_rot["x_max"]
    y_min = white_frame_rot["y_min"]
    y_max = white_frame_rot["y_max"]

    # crop grid region
    grid_crop = rotated_img[y_min:y_max, x_min:x_max]

    # invert: cells are black → become white
    grid_inv = 255 - grid_crop

    # connected components
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        (grid_inv > 128).astype(np.uint8),
        connectivity=8
    )

    cells = []

    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]

        # filter by size
        if w < min_size or h < min_size:
            continue
        if w > max_size or h > max_size:
            continue

        cx, cy = centroids[i]

        cells.append({
            "bbox": (x + x_min, y + y_min, w, h),
            "center": (cx + x_min, cy + y_min),
            "local_bbox": (x, y, w, h),
            "local_center": (cx, cy),
            "label": "cell"
        })

    return cells

def group_cells_into_rows(grid_cells, tolerance=20):
    """
    Groups grid cells into rows based on their centroid Y coordinate.
    Returns a list of rows, each row is a list of cells sorted by X.
    """

    rows = []

    for cell in grid_cells:
        cx, cy = cell["center"]

        placed = False

        # try to place into an existing row
        for row in rows:
            # compare with first cell in row
            _, cy_row = row[0]["center"]
            if abs(cy - cy_row) <= tolerance:
                row.append(cell)
                placed = True
                break

        # create new row
        if not placed:
            rows.append([cell])

    # sort rows by Y
    rows.sort(key=lambda row: row[0]["center"][1])

    # sort each row by X
    for row in rows:
        row.sort(key=lambda cell: cell["center"][0])

    return rows

def compute_grid_size(rows):
    """
    Computes puzzle grid height and width from grouped rows.
    rows: list of lists of cells (already sorted)
    """
    height = len(rows)
    width = len(rows[0]) if height > 0 else 0
    return height, width

def assign_digits_to_grid(rows, digit_groups, width, height, tol=20):
    """
    Assigns digits from digit_groups to grid rows/columns based on centroid proximity.
    rows: list of rows, each row is list of cells sorted by X
    digit_groups: dict with 4 lists of digit components
    """

    # prepare output lists
    visible_from_top = [None] * width
    visible_from_bottom = [None] * width
    visible_from_left = [None] * height
    visible_from_right = [None] * height

    # --- TOP ---
    for digit in digit_groups["visible_from_top"]:
        dx, dy = digit["center"]

        for col in range(width):
            cell = rows[0][col]
            cx, cy = cell["center"]

            if abs(dx - cx) <= tol:
                visible_from_top[col] = digit
                break

    # --- BOTTOM ---
    for digit in digit_groups["visible_from_bottom"]:
        dx, dy = digit["center"]

        for col in range(width):
            cell = rows[-1][col]
            cx, cy = cell["center"]

            if abs(dx - cx) <= tol:
                visible_from_bottom[col] = digit
                break

    # --- LEFT ---
    for digit in digit_groups["visible_from_left"]:
        dx, dy = digit["center"]

        for row_idx in range(height):
            cell = rows[row_idx][0]
            cx, cy = cell["center"]

            if abs(dy - cy) <= tol:
                visible_from_left[row_idx] = digit
                break

    # --- RIGHT ---
    for digit in digit_groups["visible_from_right"]:
        dx, dy = digit["center"]

        for row_idx in range(height):
            cell = rows[row_idx][-1]
            cx, cy = cell["center"]

            if abs(dy - cy) <= tol:
                visible_from_right[row_idx] = digit
                break

    return {
        "top": visible_from_top,
        "bottom": visible_from_bottom,
        "left": visible_from_left,
        "right": visible_from_right
    }


def ocr_digit_groups(rotated_img, digit_assignment):
    """
    Performs OCR on all digit groups (top, bottom, left, right).
    Returns dict with lists of recognized digits or None.
    """

    result = {
        "top": [],
        "bottom": [],
        "left": [],
        "right": []
    }

    # TOP
    for comp in digit_assignment["top"]:
        if comp is None:
            result["top"].append(None)
        else:
            result["top"].append(ocr_digit_component(rotated_img, comp))

    # BOTTOM
    for comp in digit_assignment["bottom"]:
        if comp is None:
            result["bottom"].append(None)
        else:
            result["bottom"].append(ocr_digit_component(rotated_img, comp))

    # LEFT
    for comp in digit_assignment["left"]:
        if comp is None:
            result["left"].append(None)
        else:
            result["left"].append(ocr_digit_component(rotated_img, comp))

    # RIGHT
    for comp in digit_assignment["right"]:
        if comp is None:
            result["right"].append(None)
        else:
            result["right"].append(ocr_digit_component(rotated_img, comp))

    return result

def ocr_digit_component(rotated_img, comp):
    """
    Extracts ROI for a digit component and classifies it using classify_digit_by_stats.
    rotated_img: binary image (0/255)
    comp: dict with bbox and other metadata
    """

    x, y, w, h = comp["bbox"]

    roi = rotated_img[y:y+h, x:x+w]

    # ensure ROI is binary (0/255)
    roi_bin = (roi > 128).astype(np.uint8) * 255

    digit = classify_digit_by_stats(roi_bin, 55)

    return digit


# complete_grid: Piramids grids are square, from 4x4 to 8x8.
GRID_MIN_N = 4
GRID_MAX_N = 8
# Two detected cells are neighbours in a row (column) when their centres differ by less than
# NEIGHBOUR_MAX_SHIFT of a cell in the other direction and their distance is between
# NEIGHBOUR_MIN_STEP and NEIGHBOUR_MAX_STEP of a cell (exactly one cell apart).
NEIGHBOUR_MAX_SHIFT = 0.3
NEIGHBOUR_MIN_STEP = 0.8
NEIGHBOUR_MAX_STEP = 1.3


def cell_pitch(cells, axis):
    """
    Distance between the centres of neighbouring cells along axis (0 = x, 1 = y): median of
    the distances from each detected cell to its nearest neighbour in that direction.
    None if no two detected cells are neighbours.
    """
    other = 1 - axis
    size = np.median([c["bbox"][2 + axis] for c in cells])
    steps = []
    for a in cells:
        best = None
        for b in cells:
            d = b["center"][axis] - a["center"][axis]
            if abs(b["center"][other] - a["center"][other]) > NEIGHBOUR_MAX_SHIFT * size:
                continue
            if NEIGHBOUR_MIN_STEP * size <= d <= NEIGHBOUR_MAX_STEP * size and (best is None or d < best):
                best = d
        if best is not None:
            steps.append(best)
    return float(np.median(steps)) if steps else None


def line_centres(frame_min, frame_size, n, positions):
    """
    Centres of the n columns (or rows): the median centre of the detected cells assigned to
    each of them, or the regular position frame_min + (i + 0.5) * frame_size / n where no
    cell was detected. positions: list of (index, centre).
    Returns the list of n centres.
    """
    step = frame_size / n
    centres = []
    for i in range(n):
        found = [p for idx, p in positions if idx == i]
        centres.append(float(np.median(found)) if found else frame_min + (i + 0.5) * step)
    return centres


def complete_grid(cells, white_frame_rot):
    """
    Completes the grid when some cells were not detected (e.g. 2026/01/50_1: inner lines
    broken in the scan, so neighbouring cells merge into one black area that find_grid_cells
    drops as too large; the rows then have different lengths and rows[-1][col] fails).

      1. pitch: distance between neighbouring detected cells (cell_pitch), in x and in y,
      2. n = frame width / pitch_x = frame height / pitch_y (rounded); the grid must be
         square and GRID_MIN_N <= n <= GRID_MAX_N,
      3. every detected cell gets its column / row index from its position in the frame,
      4. column / row centres: median of the detected cells in it, else the regular position,
      5. n x n cells: a detected cell keeps its own bbox ("detected": True); a missing one
         gets a bbox of the median cell size around its column / row centre ("detected": False).

    Returns rows (n lists of n cells, top -> bottom, left -> right), or None when the grid
    cannot be determined (too few cells, not square, size out of range) - the caller then
    keeps the old grouping (group_cells_into_rows).
    """
    if len(cells) < 2:
        return None
    pitch_x, pitch_y = cell_pitch(cells, 0), cell_pitch(cells, 1)
    if pitch_x is None and pitch_y is None:
        return None
    pitch_x = pitch_x or pitch_y
    pitch_y = pitch_y or pitch_x

    x_min, y_min = white_frame_rot["x_min"], white_frame_rot["y_min"]
    frame_w = white_frame_rot["x_max"] - x_min
    frame_h = white_frame_rot["y_max"] - y_min
    n_cols, n_rows = int(round(frame_w / pitch_x)), int(round(frame_h / pitch_y))
    if n_cols != n_rows or not GRID_MIN_N <= n_cols <= GRID_MAX_N:
        return None
    n = n_cols

    placed = {}
    for c in cells:
        cx, cy = c["center"]
        col = int((cx - x_min) / (frame_w / n))
        row = int((cy - y_min) / (frame_h / n))
        if not (0 <= col < n and 0 <= row < n):
            continue
        # two cells in one place: keep the one closest to the regular centre
        expected = (x_min + (col + 0.5) * frame_w / n, y_min + (row + 0.5) * frame_h / n)
        dist = abs(cx - expected[0]) + abs(cy - expected[1])
        if (row, col) not in placed or dist < placed[(row, col)][0]:
            placed[(row, col)] = (dist, c)

    col_x = line_centres(x_min, frame_w, n, [(col, c["center"][0]) for (row, col), (_, c) in placed.items()])
    row_y = line_centres(y_min, frame_h, n, [(row, c["center"][1]) for (row, col), (_, c) in placed.items()])
    w = int(np.median([c["bbox"][2] for c in cells]))
    h = int(np.median([c["bbox"][3] for c in cells]))

    rows = []
    for r in range(n):
        row = []
        for col in range(n):
            if (r, col) in placed:
                cell = dict(placed[(r, col)][1], detected=True)
            else:
                cx, cy = col_x[col], row_y[r]
                cell = {"bbox": (int(cx - w / 2), int(cy - h / 2), w, h), "center": (cx, cy),
                        "label": "cell", "detected": False}
            row.append(cell)
        rows.append(row)
    return rows
