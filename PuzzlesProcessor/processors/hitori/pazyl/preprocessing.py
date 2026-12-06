import cv2
import numpy as np
from processors.common.ocr_board_common import (
    resize_to_smallest,
    compute_mse
)

def binarize_hitori_pazyl(img):
    """
    Simple binary conversion for Hitori puzzles from Pazyl.
    Keeps white cells white and black cells black.
    """

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # simple global threshold
    _, bin_img = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY)

    return bin_img

def find_white_cells(bin_img, min_size=30, max_size=65):
    """
    Finds white Hitori cells (with or without digits).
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
        if h - 2 <= w <= h + 2 and min_size <= w <= max_size :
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

def classify_hitori_cell(roi, templates):
    best_label = None
    best_mse = float("inf")

    for tmpl in templates:
        tmpl_img = tmpl["img"]

        roi_resized, tmpl_resized = resize_to_smallest(roi, tmpl_img)
        mse = compute_mse(roi_resized, tmpl_resized)

        if mse < best_mse:
            best_mse = mse
            best_label = tmpl["label"]

    return best_label
