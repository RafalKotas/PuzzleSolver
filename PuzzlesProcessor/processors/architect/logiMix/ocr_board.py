import cv2
import numpy as np
import os

def cell_components(inv, min_size, max_size, max_cells=4):
    """
        Connected components of `inv` that are grid cells.

        A cell is a component with width and height in [min_size, max_size].
        Where a grid line between neighbouring cells is broken (printing / scanning),
        2 or more cells form ONE component: as high as a cell but k times as wide
        (or as wide as a cell but k times as high). Such a component is split into
        k cells of equal size – like a box of touching digits in the nonogram ID.
            k = round(width / cell size), the cell size = median size of the
            normal cells; the long side must fit k cells (+ the missing lines)

        Returns (cells, labels): cells as dicts with bbox, centroid (centre of the box
        for split cells), area, label, parts (1 = normal cell, k = split from k cells).
    """
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(inv)

    def fits(v):
        return min_size <= v <= max_size

    normal = [i for i in range(1, num_labels) if fits(stats[i][2]) and fits(stats[i][3])]
    size = float(np.median([max(stats[i][2], stats[i][3]) for i in normal])) if normal else (min_size + max_size) / 2

    cells = []
    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]
        if fits(w) and fits(h):
            cells.append({"bbox": (x, y, w, h), "centroid": centroids[i], "area": area,
                          "label": i, "parts": 1})
            continue

        # Merged cells: one side = a cell, the other = k cells
        for long_side, short_side, horizontal in ((w, h, True), (h, w, False)):
            if not fits(short_side):
                continue
            k = int(round(long_side / size))
            if not 2 <= k <= max_cells or not k * min_size <= long_side <= k * max_size:
                continue
            for part in range(k):
                if horizontal:
                    px0, px1 = x + round(part * w / k), x + round((part + 1) * w / k)
                    bbox = (px0, y, px1 - px0, h)
                else:
                    py0, py1 = y + round(part * h / k), y + round((part + 1) * h / k)
                    bbox = (x, py0, w, py1 - py0)
                bx, by, bw, bh = bbox
                cells.append({"bbox": bbox, "centroid": np.array([bx + bw / 2, by + bh / 2]),
                              "area": area // k, "label": i, "parts": k})
            break

    return cells, labels


def find_architect_cells(bin_img, min_size=100, max_size=150):
    """
    Finds Architect puzzle cells as large connected components of black pixels.
    Cells merged by a broken grid line are split (see cell_components).
    Returns: (cells, inv, labels)
    """

    # invert the binary image so cells become white components
    inv = 255 - bin_img

    cells, labels = cell_components(inv, min_size, max_size)
    for cell in cells:
        x, y, w, h = cell["bbox"]
        cell["img"] = bin_img[y:y+h, x:x+w]

    return cells, inv, labels

def find_cell_backgrounds(inv, min_size=100, max_size=130):
    """
    Backgrounds of the cells – the same components as the cells (split the same way),
    so a split cell gets its own half / third of the merged background.
    """
    cells, _ = cell_components(inv, min_size, max_size)
    return [{"bbox": c["bbox"], "centroid": c["centroid"], "label": c["label"]} for c in cells]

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
                elif area > 300:
                    print("area too small : " + str(area))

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