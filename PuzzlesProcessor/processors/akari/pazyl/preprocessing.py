import cv2
import numpy as np

from processors.common.ocr_board_common import resize_to_smallest

TEMPLATE_PATH = "data/akari/pazyl/templates"

def binarize_akari_pazyl(img):
    """
    Simple binary conversion for Akari puzzles from Pazyl.
    Keeps white cells white and black cells black.
    """

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # simple global threshold
    _, bin_img = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY)

    return bin_img

def find_white_cells(bin_img, max_size=50):
    """
    Finds white Akari cells (with or without digits).
    bin_img: binary image (0 = black, 255 = white)
    Returns: list of cell dicts with bbox and ROI.
    """

    # mask of white pixels
    mask = (bin_img == 255).astype(np.uint8)

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask)

    cells = []

    for i in range(1, num_labels):  # skip background
        x, y, w, h, area = stats[i]

        # filter by expected cell size
        if w == h and w <= max_size :
            roi = bin_img[y:y+h, x:x+w]

            cells.append({
                "bbox": (x, y, w, h),
                "roi": roi,
                "label": i
            })

    return cells

def cluster_centroids(values, tolerance=5):
    """
    Groups centroid coordinates into clusters with given tolerance.
    Example: [101, 103, 150, 152] → [[101,103], [150,152]]
    Returns cluster centers.
    """

    values = sorted(values)
    clusters = []
    current = [values[0]]

    for v in values[1:]:
        if abs(v - current[-1]) <= tolerance:
            current.append(v)
        else:
            clusters.append(current)
            current = [v]

    clusters.append(current)

    # return mean of each cluster
    return [sum(c)/len(c) for c in clusters]


def compute_unique_centroids(cells, tolerance=5):
    """
    Computes unique X and Y centroid positions for Akari white cells.
    """

    xs = []
    ys = []

    for cell in cells:
        x, y, w, h = cell["bbox"]
        cx = x + w/2
        cy = y + h/2
        xs.append(cx)
        ys.append(cy)

    unique_x = cluster_centroids(xs, tolerance)
    unique_y = cluster_centroids(ys, tolerance)

    return unique_x, unique_y

def sort_cells_into_grid(cells, unique_x, unique_y, tolerance=5):
    """
    Sorts detected white Akari cells into a grid structure.
    Missing cells (black squares) are represented as None.

    cells: list of dicts with bbox and roi
    unique_x: sorted list of unique centroid X positions (columns)
    unique_y: sorted list of unique centroid Y positions (rows)
    """

    # prepare empty grid
    rows = len(unique_y)
    cols = len(unique_x)

    grid = [[None for _ in range(cols)] for _ in range(rows)]

    # assign each cell to nearest row/column
    for cell in cells:
        x, y, w, h = cell["bbox"]
        cx = x + w/2
        cy = y + h/2

        # find nearest row
        row_idx = None
        for i, uy in enumerate(unique_y):
            if abs(cy - uy) <= tolerance:
                row_idx = i
                break

        # find nearest column
        col_idx = None
        for j, ux in enumerate(unique_x):
            if abs(cx - ux) <= tolerance:
                col_idx = j
                break

        if row_idx is not None and col_idx is not None:
            grid[row_idx][col_idx] = cell

    return grid

def fill_missing_cells(bin_img, grid, unique_x, unique_y):
    """
    Fills missing Akari cells (black squares) in the grid.
    Each cell gets a bounding box and ROI.
    Black cells may contain digits 0–4 or be empty (X).
    """

    rows = len(unique_y)
    cols = len(unique_x)

    # Estimate cell size from existing white cells
    sizes = []
    for row in grid:
        for cell in row:
            if cell is not None:
                _, _, w, h = cell["bbox"]
                sizes.append((w, h))

    avg_w = int(np.mean([s[0] for s in sizes]))
    avg_h = int(np.mean([s[1] for s in sizes]))

    # Build full grid with bounding boxes
    full_grid = [[None for _ in range(cols)] for _ in range(rows)]

    for r in range(rows):
        for c in range(cols):

            if grid[r][c] is not None:
                # already have a white cell
                full_grid[r][c] = grid[r][c]
                continue

            # compute bounding box for missing cell
            cx = unique_x[c]
            cy = unique_y[r]

            x = int(cx - avg_w / 2)
            y = int(cy - avg_h / 2)
            w = avg_w
            h = avg_h

            roi = bin_img[y:y+h, x:x+w]

            digit = detect_digit_in_black_cell(roi)

            full_grid[r][c] = {
                "bbox": (x, y, w, h),
                "roi": roi,
                "digit": digit
            }

    return full_grid

def detect_digit_in_black_cell(roi):
    return classify_digit_mse(roi)

def classify_digit_mse(roi):
    """
    Classifies ROI as one of: 0,1,2,3,4,X using MSE to templates.
    ROI is grayscale.
    """

    best_digit = "X"
    best_mse = float("inf")

    for digit in ["0", "1", "2", "3", "4", "X"]:
        tmpl = cv2.imread(f"{TEMPLATE_PATH}/{digit}.png", cv2.IMREAD_GRAYSCALE)

        # dopasowanie rozmiaru do najmniejszego
        roi_resized, tmpl_resized = resize_to_smallest(roi, tmpl)

        mse = compute_mse(roi_resized, tmpl_resized)

        if mse < best_mse:
            best_mse = mse
            best_digit = digit

    return best_digit

def compute_mse(img1, img2):
    """
    Computes mean squared error between two same-sized grayscale images.
    """
    diff = img1.astype(np.float32) - img2.astype(np.float32)
    return np.mean(diff ** 2)

def build_board_from_full_grid(full_grid):
    """
    Converts full Akari grid (white + black cells with digits)
    into board[][] format used in JSON output.
    """

    board = []

    for row in full_grid:
        row_out = []
        for cell in row:

            # białe komórki → mają "label", nie mają "digit"
            if "digit" not in cell:
                row_out.append("-")   # białe pole
            else:
                # czarne komórki → mają "digit"
                row_out.append(cell["digit"])

        board.append(row_out)

    return board
