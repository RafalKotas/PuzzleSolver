import os
import cv2
import numpy as np
from processors.common.ocr_board_common import (
    resize_to_smallest,
    compute_mse
)

TEMPLATE_DIRS = {
    "digits": "data/hitori/pazyl/templates/digits",
    "lower": "data/hitori/pazyl/templates/letters/lower",
    "upper": "data/hitori/pazyl/templates/letters/upper"
}

HEIGHT_GROUPS = {
    "small": {"a", "c", "e", "m", "n", "o", "r", "s", "u", "w", "z"},
    "medium": {"A", "E", "J", "K", "P", "R", "S", "V", "X", "t", "b", "d", "g", "h", "k", "l", "p", "q"},
    "digits": {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9"}
}

# --- SEGMENT SUBGROUPS ---
SUBGROUPS = {
    "small": {
        1: {"m", "n", "r", "u", "w"},
        2: {"c", "o"},
        3: {"a", "e", "s", "z"}   # later split into ["e","z"] vs ["a","s"]
    },
    "medium": {
        1: {"h", "k", "l", "t", "K", "V", "X"},
        2: {"b", "d", "p", "q", "A", "J", "P", "R"},
        3: {"g", "E", "S"}
    },
    "digits": {
        1: {"1", "4"},
        2: {"0", "2", "4", "7"},
        3: {"3", "5", "6", "8", "9"}
    }
}

# --- SMALL/3 SUBGROUP SPLIT ---
SUBGROUPS_SMALL_3 = {
    "ez": {"e", "z"},
    "as": {"a", "s"}
}

def load_all_hitori_templates():
    templates = {
        "small": [],
        "medium": [],
        "digits": []
    }

    for category, dir_path in TEMPLATE_DIRS.items():
        for file_name in os.listdir(dir_path):
            if file_name.lower().endswith(".png"):
                label = os.path.splitext(file_name)[0]
                full_path = os.path.join(dir_path, file_name)
                img = cv2.imread(full_path, cv2.IMREAD_GRAYSCALE)

                img = 255 - img  # invert

                # assign to height group
                if label in HEIGHT_GROUPS["small"]:
                    templates["small"].append({"label": label, "img": img})
                elif label in HEIGHT_GROUPS["medium"]:
                    templates["medium"].append({"label": label, "img": img})
                else:
                    templates["digits"].append({"label": label, "img": img})

    return templates


def classify_height_group(h):
    if h <= 16:
        return "small"
    elif h <= 21:
        return "medium"
    else:
        return "digits"


def compute_symbol_height(roi_inv):
    ys, xs = np.where(roi_inv > 128)
    if len(ys) == 0:
        return 0
    return np.max(ys) - np.min(ys) + 1


def count_middle_segments(roi_inv):
    ys, xs = np.where(roi_inv > 128)
    if len(xs) == 0:
        return 0

    min_x = np.min(xs)
    max_x = np.max(xs)
    mid_x = (min_x + max_x) // 2

    col = roi_inv[:, mid_x]
    col_bin = (col > 128).astype(np.uint8)

    segments = 0
    in_segment = False

    for val in col_bin:
        if val == 1 and not in_segment:
            segments += 1
            in_segment = True
        elif val == 0:
            in_segment = False

    return segments

def classify_small_3(roi_inv):
    inner = find_inner_white_component(roi_inv)

    if inner is None:
        # no inner hole → s or z
        horizontal_seg_count = count_horizontal_segments(roi_inv)
        if horizontal_seg_count >= 2:
            return {"z"}
        else:
            return {"s"}

    # inner hole exists → a or e
    cx_inner, cy_inner = inner

    # compute symbol centroid
    ys, xs = np.where(roi_inv > 128)
    cy_symbol = (np.min(ys) + np.max(ys)) / 2

    if cy_inner > cy_symbol:
        return {"a"}
    else:
        return {"e"}

def find_inner_white_component(roi_inv):
    """
    Detects inner hole (for 'a' and 'e').
    roi_inv = white letter on black background.
    We invert again to get: black letter, white background, white hole.
    """

    # invert again: letter becomes black, background + hole become white
    roi_double_inv = 255 - roi_inv

    # binary mask of white pixels
    mask = (roi_double_inv > 128).astype(np.uint8)

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)

    if num_labels <= 1:
        return None  # only background

    # largest component = background
    largest_idx = np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1

    # find any smaller component = inner hole
    inner_idx = None
    for i in range(1, num_labels):
        if i != largest_idx:
            inner_idx = i
            break

    if inner_idx is None:
        return None

    cy, cx = centroids[inner_idx]
    return cy, cx

def count_horizontal_segments(roi_inv):
    ys, xs = np.where(roi_inv > 128)
    if len(ys) == 0:
        return 0

    min_y = np.min(ys)
    max_y = np.max(ys)
    mid_y = (min_y + max_y) // 2

    row = roi_inv[mid_y, :]
    row_bin = (row > 128).astype(np.uint8)

    segments = 0
    in_segment = False

    for val in row_bin:
        if val == 1 and not in_segment:
            segments += 1
            in_segment = True
        elif val == 0:
            in_segment = False

    return segments

def sort_cells_into_grid_hitori(cells, unique_x, unique_y, tolerance=5):
    rows = len(unique_y)
    cols = len(unique_x)

    grid = [[None for _ in range(cols)] for _ in range(rows)]

    for cell in cells:
        x, y, w, h = cell["bbox"]
        cx = x + w/2
        cy = y + h/2

        row_idx = None
        col_idx = None

        for i, uy in enumerate(unique_y):
            if abs(cy - uy) <= tolerance:
                row_idx = i
                break

        for j, ux in enumerate(unique_x):
            if abs(cx - ux) <= tolerance:
                col_idx = j
                break

        if row_idx is not None and col_idx is not None:
            grid[row_idx][col_idx] = cell

    return grid


def classify_hitori_cell(roi, templates):
    roi_inv = 255 - roi

    symbol_h = compute_symbol_height(roi_inv)
    group = classify_height_group(symbol_h)

    segments = count_middle_segments(roi_inv)

    # --- SMALL GROUP ---
    if group == "small":
        if segments == 3:
            subgroup = classify_small_3(roi_inv)
        else:
            subgroup = SUBGROUPS["small"].get(segments, None)

        candidates = [tmpl for tmpl in templates["small"] if tmpl["label"] in subgroup]

    # --- MEDIUM GROUP ---
    elif group == "medium":
        subgroup = SUBGROUPS["medium"].get(segments, None)
        candidates = [tmpl for tmpl in templates["medium"] if tmpl["label"] in subgroup]

    # --- DIGITS GROUP ---
    else:
        subgroup = SUBGROUPS["digits"].get(segments, None)
        candidates = [tmpl for tmpl in templates["digits"] if tmpl["label"] in subgroup]

    # fallback
    if subgroup is None:
        candidates = templates[group]

    # MSE
    best_label = None
    best_mse = float("inf")

    for tmpl in candidates:
        roi_resized, tmpl_resized = resize_to_smallest(roi_inv, tmpl["img"])
        mse = compute_mse(roi_resized, tmpl_resized)
        if mse < best_mse:
            best_mse = mse
            best_label = tmpl["label"]

    return best_label

def build_hitori_board(grid, templates):
    board = []

    for row in grid:
        row_out = []
        for cell in row:
            roi = cell["roi"]
            label = classify_hitori_cell(roi, templates)
            row_out.append(label)
        board.append(row_out)

    return board
