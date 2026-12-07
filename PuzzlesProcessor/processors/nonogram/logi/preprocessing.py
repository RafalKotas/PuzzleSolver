"""
Preprocessing of a Logi / LogiMix nonogram scan.

Steps:
  1. Binarize the original scan (ink = white, paper = black).
  2. Find the grid: the connected component with the largest horizontal span
     (the board together with the lines of both clue areas).
  3. Tilt: take the lowest grid pixel in every column, keep only those lying on the
     bottom grid line (drop pieces of the side borders / clue lines), compare its left
     and right end and compute the angle.
  4. Rotate the scan by that angle and binarize it again; find the grid once more.

The tilt is measured on the grid itself, not on a fixed strip at the bottom of
the image, so margins, the puzzle ID under the grid or a small puzzle on a large
page do not matter.
"""

import math

import cv2
import numpy as np

from processors.common.components import component_pixels, find_components
from processors.nonogram.logi.grid_detection import draw_points, mark_component


def binarize(img, thresh=180):
    """BGR -> binary: dark pixels (lines, digits) become white (255)."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, bin_img = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY_INV)
    return bin_img


def rotate_image(img, angle_deg, fill=(255, 255, 255)):
    """
        Rotates the image by the given angle (in degrees) around its center.

        The image is first padded with white on every side, by as much as the rotation
        can move a pixel near the border. Without it, content close to the edge of the
        scan is rotated out of the image and lost – e.g. the puzzle ID printed just above
        the bottom edge lost its bottom part (digits cut by a straight line) and the
        small 'o' completely (logi 2025/10/3_2, logi 2025/12/18_19).
        So the result is a bit bigger than the input (by 2 × pad in both directions).
        Returns the rotated image.
    """
    h, w = img.shape[:2]
    pad = int(math.ceil(0.5 * max(h, w) * abs(math.sin(math.radians(angle_deg))))) + 2
    padded = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=fill)
    ph, pw = padded.shape[:2]
    rotation_matrix = cv2.getRotationMatrix2D((pw // 2, ph // 2), angle_deg, 1.0)
    return cv2.warpAffine(
        padded,
        rotation_matrix,
        (pw, ph),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=fill,
    )


def find_grid_component(bin_img):
    """
        Grid = the connected component with the largest horizontal span.
        Returns its pixels as a list of (y, x).
    """
    components, labels = find_components(bin_img)
    if not components:
        raise ValueError("No grid found: the binarized image has no white components")
    widest = max(components, key=lambda c: c.w)
    return component_pixels(labels, widest)


def extract_lowest_points_per_column(component):
    """
        For each X coordinate, finds the lowest (max Y) pixel belonging to the grid component.
        Returns a list of (x, y) points sorted by X – the bottom edge of the grid.
    """
    lowest = {}
    for (y, x) in component:
        if y > lowest.get(x, -1):
            lowest[x] = y
    return [(x, lowest[x]) for x in sorted(lowest)]


def keep_bottom_edge(points, max_step=3, max_x_gap=10, tolerance=5):
    """
        Keeps only the points that lie on the bottom grid line.

        Lowest-per-column points are not all on the bottom line: at the ends of the
        grid some columns contain only a piece of a vertical border line (the right
        edge is slightly tilted or bent) or a horizontal clue line sticking out further
        than the bottom line. Their "lowest" pixel is somewhere higher up.

        1. Split the points (sorted by X) into runs where neighbours are close:
           X gap <= max_x_gap and Y step <= max_step.
        2. The longest run is the bottom line; fit a straight line to it.
        3. Keep every point within `tolerance` px of that line (this also brings back
           parts of the bottom line separated by a small break).
    """
    if len(points) < 2:
        return list(points)

    pts = sorted(points)
    runs, current = [], [pts[0]]
    for prev, cur in zip(pts, pts[1:]):
        if cur[0] - prev[0] <= max_x_gap and abs(cur[1] - prev[1]) <= max_step:
            current.append(cur)
        else:
            runs.append(current)
            current = [cur]
    runs.append(current)

    longest = max(runs, key=len)
    if len(longest) < 2:
        return list(pts)

    xs = np.array([p[0] for p in longest], dtype=float)
    ys = np.array([p[1] for p in longest], dtype=float)
    slope, intercept = np.polyfit(xs, ys, 1)
    return [p for p in pts if abs(p[1] - (slope * p[0] + intercept)) <= tolerance]


def find_trend_points(line_points, n=20):
    """
        Takes N leftmost and N rightmost points of the bottom grid line
        and returns the lowest point of each group: (lowest_left, lowest_right).
    """
    if not line_points:
        return None, None

    sorted_points = sorted(line_points, key=lambda p: p[0])

    # If there are fewer points than 2*N, reduce N
    if len(sorted_points) < 2 * n:
        n = max(1, len(sorted_points) // 10)

    left_group = sorted_points[:n]
    right_group = sorted_points[-n:]

    if not left_group or not right_group:
        return None, None

    lowest_left = max(left_group, key=lambda p: p[1])
    lowest_right = max(right_group, key=lambda p: p[1])
    return lowest_left, lowest_right


def compute_tilt_angle(lowest_left, lowest_right, detect_threshold_deg=0.1):
    """
        Computes the rotation angle (in degrees) required to make the grid horizontal.

        - If |angle| < detect_threshold_deg → return 0 (image is already straight)
        - Otherwise return the computed angle (positive = CCW in OpenCV)
    """
    x1, y1 = lowest_left
    x2, y2 = lowest_right

    dx = x2 - x1
    dy = y2 - y1
    if dx == 0:
        return 0.0

    angle_deg = math.degrees(math.atan(dy / dx))
    if abs(angle_deg) < detect_threshold_deg:
        return 0.0
    return angle_deg


def preprocess_image(img, base, images):
    """
        img    – original BGR image
        base   – file name without extension (prefix of debug images)
        images – DebugImages

        Returns (binary straightened image, grid component pixels (y, x)).
    """
    # 1–2. Binarize the original scan and find the grid
    bin_img = binarize(img)
    grid_comp = find_grid_component(bin_img)
    images.save(f"{base}_step1_binary.png", bin_img)

    # 3. Tilt from the bottom edge of the grid
    all_points = extract_lowest_points_per_column(grid_comp)
    line_points = keep_bottom_edge(all_points)
    lowest_left, lowest_right = find_trend_points(line_points)
    angle = compute_tilt_angle(lowest_left, lowest_right)

    if images.enabled:
        images.save(f"{base}_step2_grid_marked.png", mark_component(bin_img, grid_comp))
        images.save(f"{base}_step3_trend_points.png",
                    draw_points(bin_img, [(p, (0, 0, 255)) for p in line_points]
                                + [(lowest_left, (0, 255, 0)), (lowest_right, (0, 0, 255))], radius=3))

    # 4. Straight already -> nothing to do; otherwise rotate, binarize and find the grid again
    if angle == 0.0:
        return bin_img, grid_comp

    bin_full = binarize(rotate_image(img, angle))
    grid_comp = find_grid_component(bin_full)
    if images.enabled:
        images.save(f"{base}_step4_rotated_binary.png", bin_full)
        images.save(f"{base}_step5_rotated_grid_marked.png", mark_component(bin_full, grid_comp))

    return bin_full, grid_comp