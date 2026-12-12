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
            if cell.get("synthetic"):
                # reconstructed cell (complete_grid): its background is its own box
                cell["background"] = {"bbox": cell["bbox"], "centroid": cell["centroid"], "label": None}
                continue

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

# ---------------------------------------------------------------------------
# Grid completion (cells hidden by broken grid lines)
# ---------------------------------------------------------------------------

LATTICE_MAX_RESIDUAL = 0.25     # of the pitch: cells further from the fitted lattice are outliers
SYNTHETIC_SHRINK = 0.06         # of the cell size, cut from every side of a reconstructed cell


def estimate_pitch(cells, axis, size):
    """
        Distance between centres of neighbouring cells along x (axis 0) or y (axis 1):
        median of the gaps between cells in the same row / column that are 0.6–1.6
        cell sizes apart. None if there are no such pairs.
    """
    other = 1 - axis
    gaps = []
    for a in cells:
        for b in cells:
            d = b["centroid"][axis] - a["centroid"][axis]
            if 0.6 * size <= d <= 1.6 * size and abs(b["centroid"][other] - a["centroid"][other]) < 0.5 * size:
                gaps.append(d)
    return float(np.median(gaps)) if gaps else None


def fit_lattice(cells, idx):
    """
        Least squares fit of an (affine) lattice to the cell centres:
            cx = x0 + px * c + sx * r
            cy = y0 + py * r + sy * c
        sx, sy absorb a small remaining tilt / shear of the scan.
        idx: list of (r, c) for the cells. Returns (coef_x, coef_y) = ([x0, px, sx], [y0, py, sy]).
    """
    A = np.array([[1.0, c, r] for r, c in idx])
    cx = np.array([cell["centroid"][0] for cell in cells], dtype=float)
    cy = np.array([cell["centroid"][1] for cell in cells], dtype=float)
    coef_x = np.linalg.lstsq(A, cx, rcond=None)[0]
    coef_y = np.linalg.lstsq(np.array([[1.0, r, c] for r, c in idx]), cy, rcond=None)[0]
    return coef_x, coef_y


def lattice_centre(coef_x, coef_y, r, c):
    return (coef_x[0] + coef_x[1] * c + coef_x[2] * r,
            coef_y[0] + coef_y[1] * r + coef_y[2] * c)


def lattice_index(coef_x, coef_y, cx, cy):
    """(r, c) of the lattice position nearest to the point (inverse of lattice_centre)."""
    M = np.array([[coef_x[2], coef_x[1]], [coef_y[1], coef_y[2]]])     # [r, c] -> offsets
    r, c = np.linalg.solve(M, np.array([cx - coef_x[0], cy - coef_y[0]]))
    return int(round(r)), int(round(c))


def complete_grid(cells, region_shape):
    """
        Builds the grid (rows of cells) from the detected cells and reconstructs the
        cells that were not detected (a broken grid line merges them with neighbours
        into one irregular white area, so they fail the size filter).

        1. pitch (distance between neighbouring cell centres) from the detected cells,
        2. every cell gets (r, c) from its position in the region (the region starts at
           the outer grid frame),
        3. a lattice is fitted to all cell centres (fit_lattice, least squares), cells far
           from it are dropped as outliers, the indices are recomputed and the lattice
           refitted,
        4. number of rows / columns = region size / pitch,
        5. every position without a detected cell gets a reconstructed cell: centre from
           the lattice, size = median size of the detected cells, shrunk by
           SYNTHETIC_SHRINK so no grid line gets into it ("synthetic": True).

        Same idea as constructing the 4th corner of a cell from two of its sides, but
        using all cells at once, so a single crooked line or corner does not shift it.
    """
    if not cells:
        return []
    H_img, W_img = region_shape[:2]
    normal = [c for c in cells if c.get("parts", 1) == 1] or cells
    cw = float(np.median([c["bbox"][2] for c in normal]))
    ch = float(np.median([c["bbox"][3] for c in normal]))
    size = max(cw, ch)
    px = estimate_pitch(normal, 0, size) or cw + 6
    py = estimate_pitch(normal, 1, size) or ch + 6

    # first indices: the region starts at the outer frame line
    idx = [(int(round((c["centroid"][1] - py / 2) / py)), int(round((c["centroid"][0] - px / 2) / px)))
           for c in cells]
    used = list(range(len(cells)))
    for _ in range(3):
        coef_x, coef_y = fit_lattice([cells[i] for i in used], [idx[i] for i in used])
        idx = [lattice_index(coef_x, coef_y, *c["centroid"]) for c in cells]
        pitch = min(coef_x[1], coef_y[1])
        used = [i for i, c in enumerate(cells)
                if np.hypot(*(np.array(c["centroid"]) - lattice_centre(coef_x, coef_y, *idx[i])))
                <= LATTICE_MAX_RESIDUAL * pitch]
        if len(used) < 3:
            used = list(range(len(cells)))
            break
    coef_x, coef_y = fit_lattice([cells[i] for i in used], [idx[i] for i in used])

    # grid size from the frame (region) and the pitch, at least what was detected
    rows = max(int(round(H_img / coef_y[1])), max(idx[i][0] for i in used) + 1)
    cols = max(int(round(W_img / coef_x[1])), max(idx[i][1] for i in used) + 1)

    # one detected cell per position: the one nearest to the lattice
    best = {}
    for i in used:
        r, c = idx[i]
        if not (0 <= r < rows and 0 <= c < cols):
            continue
        d = np.hypot(*(np.array(cells[i]["centroid"]) - lattice_centre(coef_x, coef_y, r, c)))
        if (r, c) not in best or d < best[(r, c)][0]:
            best[(r, c)] = (d, cells[i])

    sw, sh = cw * (1 - 2 * SYNTHETIC_SHRINK), ch * (1 - 2 * SYNTHETIC_SHRINK)
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            if (r, c) in best:
                row.append(best[(r, c)][1])
                continue
            mx, my = lattice_centre(coef_x, coef_y, r, c)
            x0 = int(max(0, round(mx - sw / 2)))
            y0 = int(max(0, round(my - sh / 2)))
            x1 = int(min(W_img, round(mx + sw / 2)))
            y1 = int(min(H_img, round(my + sh / 2)))
            row.append({"bbox": (x0, y0, x1 - x0, y1 - y0), "centroid": np.array([mx, my]),
                        "area": (x1 - x0) * (y1 - y0), "label": None, "parts": 0, "synthetic": True})
        grid.append(row)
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

# A house broken into pieces by the scan (each piece < 2000 px): the pieces inside one
# cell are joined when together they have the size of a house.
HOUSE_PIECE_MIN_AREA = 150      # px: smaller pieces (specks) are ignored
HOUSE_PIECES_MIN_AREA = 1500    # px: all pieces together (a whole house has ~2700-3000)
HOUSE_MIN_SIDE = 65             # px: box around the pieces (a whole house is ~88-92 px)
HOUSE_MAX_SIDE = 130


def house_from_pieces(stats, centroids, roi_shape):
    """
        One house from the pieces of a broken house icon in one cell, or None:
          - pieces: components of at least HOUSE_PIECE_MIN_AREA px that do not touch
            the cell border (grid line fragments do),
          - their common box must have both sides in [HOUSE_MIN_SIDE, HOUSE_MAX_SIDE]
            and their total area must be at least HOUSE_PIECES_MIN_AREA.
    """
    h, w = roi_shape[:2]
    pieces = []
    for i in range(1, len(stats)):
        x, y, bw, bh, area = stats[i]
        touches = x == 0 or y == 0 or x + bw == w or y + bh == h
        if area >= HOUSE_PIECE_MIN_AREA and not touches:
            pieces.append(i)
    if len(pieces) < 2:
        return None
    x0 = min(stats[i][0] for i in pieces)
    y0 = min(stats[i][1] for i in pieces)
    x1 = max(stats[i][0] + stats[i][2] for i in pieces)
    y1 = max(stats[i][1] + stats[i][3] for i in pieces)
    area = int(sum(stats[i][4] for i in pieces))
    if not (HOUSE_MIN_SIDE <= x1 - x0 <= HOUSE_MAX_SIDE and HOUSE_MIN_SIDE <= y1 - y0 <= HOUSE_MAX_SIDE):
        return None
    if area < HOUSE_PIECES_MIN_AREA:
        return None
    return {"bbox": (x0, y0, x1 - x0, y1 - y0), "centroid": ((x0 + x1) / 2, (y0 + y1) / 2),
            "area": area, "pieces": len(pieces)}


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

            # no whole house: maybe a house broken into pieces
            if not houses:
                joined = house_from_pieces(stats, centroids, roi.shape)
                if joined is not None:
                    houses.append(joined)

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