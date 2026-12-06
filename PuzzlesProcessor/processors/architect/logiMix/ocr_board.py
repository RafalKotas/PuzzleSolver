import cv2
import numpy as np
import os

def find_architect_cells(bin_img, min_size=100, max_size=150):
    """
    Finds Architect puzzle cells as large connected components of black pixels.
    Returns: (cells, inv, labels)
    """

    # invert the binary image so cells become white components
    inv = 255 - bin_img

    # connected components on the inverted image
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(inv)

    cells = []

    # skip background label 0
    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]

        # filter by expected cell size
        if min_size <= w <= max_size and min_size <= h <= max_size:
            cell = {
                "bbox": (x, y, w, h),
                "centroid": centroids[i],
                "area": area,
                "img": bin_img[y:y+h, x:x+w],
                "label": i,              # IMPORTANT: label used for background extraction
            }
            cells.append(cell)

    return cells, inv, labels

def find_cell_backgrounds(inv, min_size=100, max_size=130):
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(inv)
    backgrounds = []

    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]

        if min_size <= w <= max_size and min_size <= h <= max_size:
            backgrounds.append({
                "bbox": (x, y, w, h),
                "centroid": centroids[i],
                "label": i
            })

    return backgrounds

def attach_backgrounds_to_grid(grid, backgrounds):
    for row in grid:
        for cell in row:
            cx, cy = cell["centroid"]

            best = None
            best_dist = 999999

            for bg in backgrounds:
                bx, by = bg["centroid"]
                dist = (cx - bx)**2 + (cy - by)**2
                if dist < best_dist:
                    best_dist = dist
                    best = bg

            cell["background"] = best

def compute_cell_centroid(cell):
    x, y, w, h = cell["bbox"]
    cx = x + w / 2
    cy = y + h / 2
    return cx, cy

def group_cells_by_rows(cells, max_diff=10):
    cells_sorted = sorted(cells, key=lambda c: c["centroid"][1])
    rows = []
    current_row = [cells_sorted[0]]

    for cell in cells_sorted[1:]:
        prev = current_row[-1]
        if abs(cell["centroid"][1] - prev["centroid"][1]) <= max_diff:
            current_row.append(cell)
        else:
            rows.append(current_row)
            current_row = [cell]

    rows.append(current_row)
    return rows

def sort_row_by_columns(row, max_diff=10):
    row_sorted = sorted(row, key=lambda c: c["centroid"][0])
    cols = []
    current_col = [row_sorted[0]]

    for cell in row_sorted[1:]:
        prev = current_col[-1]
        if abs(cell["centroid"][0] - prev["centroid"][0]) <= max_diff:
            current_col.append(cell)
        else:
            cols.append(current_col)
            current_col = [cell]

    cols.append(current_col)
    return cols

def sort_cells_into_grid(cells):
    rows = group_cells_by_rows(cells)
    grid = []

    for row in rows:
        cols = sort_row_by_columns(row)
        # flatten columns (each col is list of 1 element)
        flat = [col[0] for col in cols]
        grid.append(flat)

    return grid

def compute_white_coverage(cell_img):
    """
    Computes the ratio of white pixels inside a cell image.
    cell_img: binary image fragment (0 = black, 255 = white)
    """
    white = np.sum(cell_img == 255)
    total = cell_img.size
    return white / total

def detect_house_in_cell(cell_img):
    """
    Detects house shapes inside a cell.

    The house icon is white on the binary image.
    We look for connected white components whose area matches
    the typical size of a house symbol.
    """

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(cell_img)

    candidates = []

    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]

        # A house is small but clearly visible
        if 200 <= area <= 2000:
            candidates.append({
                "bbox": (x, y, w, h),
                "area": area,
                "centroid": centroids[i]
            })

    return candidates

def detect_houses_in_backgrounds(region, grid, out_dir, debug=True):
    """
    Detects house icons inside each cell background.

    region – the cropped puzzle region (largest connected component)
    grid   – sorted grid of cells (each cell has a background bbox)
    """

    roi_dir = os.path.join(out_dir, "step18_cells")
    os.makedirs(roi_dir, exist_ok=True)

    results = []

    for r, row in enumerate(grid):
        for c, cell in enumerate(row):

            bg = cell.get("background")
            if bg is None:
                # no background → no houses
                results.append({"r": r, "c": c, "houses": []})
                continue

            x, y, w, h = bg["bbox"]

            # ROI(region of interest) MUST be extracted from the region
            roi = region[y:y+h, x:x+w]

            # Debug: save ROI image
            if debug:
                cv2.imwrite(os.path.join(roi_dir, f"cell_{r}_{c}.png"), roi)

            num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(roi)

            houses = []
            for i in range(1, num_labels):
                bx, by, bw, bh, area = stats[i]

                # House icons are relatively large white components
                if area >= 2000:
                    houses.append({
                        "bbox": (bx, by, bw, bh),
                        "centroid": centroids[i],
                        "area": area
                    })

            results.append({
                "r": r,
                "c": c,
                "houses": houses
            })

    return results


def build_architect_board(grid, house_results):
    height = len(grid)
    width = len(grid[0])

    board = [["-" for _ in range(width)] for _ in range(height)]

    for res in house_results:
        r = res["r"]
        c = res["c"]
        if len(res["houses"]) > 0:
            board[r][c] = "H"

    return board