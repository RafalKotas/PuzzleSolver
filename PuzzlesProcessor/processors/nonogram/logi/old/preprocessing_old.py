import cv2
import os
import numpy as np
from collections import deque
from processors.nonogram.logi.grid_detection import mark_component, save_line_points
import math

def extract_bottom_strip(image_path, output_dir=None, ratio=0.025):
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot load file: {image_path}")

    h, w = img.shape[:2]
    cut_start = int(h * (1 - ratio))
    strip = img[cut_start:h, :]

    if output_dir:
        base = os.path.splitext(os.path.basename(image_path))[0]
        cv2.imwrite(os.path.join(output_dir, f"{base}_step1_strip.png"), strip)

    return strip

def binarize_strip(strip, output_dir=None, base_name="output", thresh=180):
    gray = cv2.cvtColor(strip, cv2.COLOR_BGR2GRAY)
    _, bin_img = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY_INV)

    if output_dir:
        cv2.imwrite(os.path.join(output_dir, f"{base_name}_step2_binary.png"), bin_img)

    return bin_img

def rotate_image(img, angle_deg):
    """
        Rotates the image by the given angle (in degrees) around its center.
        Returns the rotated image.
    """
    h, w = img.shape[:2]
    center = (w // 2, h // 2)

    rotation_matrix = cv2.getRotationMatrix2D(center, angle_deg, 1.0)

    rotated = cv2.warpAffine(
        img,
        rotation_matrix,
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE
    )

    return rotated

def binarize_full_image(img, output_dir, base_name, thresh=180):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, bin_img = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY_INV)

    out_path = os.path.join(output_dir, f"{base_name}_step6_full_binary.png")
    cv2.imwrite(out_path, bin_img)
    # print(f"Binary full image saved: {out_path}")

    return bin_img

def find_connected_components(bin_img):
    """
    Returns a list of connected components.
    Each component is a list of pixel coordinates.
    BFS using 4-connectivity.
    """
    h, w = bin_img.shape
    visited = np.zeros((h, w), dtype=bool)
    components = []

    for y in range(h):
        for x in range(w):
            if bin_img[y, x] == 255 and not visited[y, x]:
                queue = deque()
                queue.append((y, x))
                visited[y, x] = True
                comp = [(y, x)]

                while queue:
                    cy, cx = queue.popleft()

                    for dy, dx in [(1,0), (-1,0), (0,1), (0,-1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w:
                            if bin_img[ny, nx] == 255 and not visited[ny, nx]:
                                visited[ny, nx] = True
                                queue.append((ny, nx))
                                comp.append((ny, nx))

                components.append(comp)

    return components

def find_largest_horizontal_extent(components):
    """
        Returns the component with the largest horizontal span.
    """
    best_comp = None
    best_extent = -1

    for comp in components:
        xs = [x for (_, x) in comp]
        extent = max(xs) - min(xs)

        if extent > best_extent:
            best_extent = extent
            best_comp = comp

    return best_comp, best_extent

def extract_lowest_points_per_column(component):
    """
        For each X coordinate, finds the lowest (max Y) pixel belonging to the grid component.
        Returns a list of (x, y) points.
    """

    # dictionary: x → y's list
    col_points = {}

    for (y, x) in component:
        if x not in col_points:
            col_points[x] = []
        col_points[x].append(y)

    lowest_points = []

    for x in sorted(col_points.keys()):
        y_max = max(col_points[x])
        lowest_points.append((x, y_max))

    return lowest_points

def analyze_line_trend(line_points, bin_img, output_dir, base_name):
    """
        Analyzes the tilt of the bottom grid line:
        - sort points by X
        - take N leftmost and N rightmost points
        - pick the lowest point in each group
        - return (lowest_left, lowest_right)
    """

    if not line_points:
        # print("No line points - unable to analyze trend.")
        return None, None

    # Sort by X coordinate
    sorted_points = sorted(line_points, key=lambda p: p[0])

    n = 20  # points count from left and right side

    # If there are fewer points than 2*N, reduce N
    if len(sorted_points) < 2 * n:
        n = max(1, len(sorted_points) // 10)

    left_group = sorted_points[:n]
    right_group = sorted_points[-n:]

    #print("line points:", len(line_points))
    #print("left_group:", left_group)
    #print("right_group:", right_group)

    if not left_group or not right_group:
        #print("Not enough points on left or right side")
        return None, None

    # Lowest points (max y)
    lowest_left = max(left_group, key=lambda p: p[1])
    lowest_right = max(right_group, key=lambda p: p[1])

    #print("\n=== Grid line trend analysis (extreme points) ===")
    #print(f"Lowest LEFT point:  x={lowest_left[0]}, y={lowest_left[1]}")
    #print(f"Lowest RIGHT point: x={lowest_right[0]}, y={lowest_right[1]}")

    # Trend
    # if lowest_right[1] > lowest_left[1]:
    #     trend = "descending (tilted down to the right)"
    # elif lowest_right[1] < lowest_left[1]:
    #     trend = "ascending (tilting up to the right)"
    # else:
    #     trend = "flat"

    #print(f"Line trend: {trend}")

    # Draw debug points
    color = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)
    radius = 3  # radius (7x7 block)

    for (x, y), col in [(lowest_left, (0, 255, 0)), (lowest_right, (0, 0, 255))]:
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                yy = y + dy
                xx = x + dx
                if 0 <= yy < color.shape[0] and 0 <= xx < color.shape[1]:
                    color[yy, xx] = col

    out_path = os.path.join(output_dir, f"{base_name}_step5_trend_points.png")
    cv2.imwrite(out_path, color)
    #print(f"Image with trend points saved: {out_path}")

    return lowest_left, lowest_right

def compute_tilt_angle(lowest_left, lowest_right,
                       detect_threshold_deg=0.1):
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
        #print("dx == 0, cannot calculate angle.")
        return 0.0

    slope = dy / dx
    angle_rad = math.atan(slope)
    angle_deg = math.degrees(angle_rad)

    #print(f"slope = {slope:.6f}, calculated angle = {angle_deg:.4f}°")

    if abs(angle_deg) < detect_threshold_deg:
        #print(f"Degree |{angle_deg:.4f}| < {detect_threshold_deg}°, I consider the image to be right.")
        return 0.0

    # KEY: we use angle_deg without changing the sign
    final_angle = angle_deg
    #print(f"Rotating by {final_angle:.4f}° (CCW positive in OpenCV)")
    return final_angle

def preprocess_image(path, output_dir, debug=False):
    base = os.path.splitext(os.path.basename(path))[0]

    # 1. Extract bottom strip
    stripe = extract_bottom_strip(path, output_dir, ratio=0.05)

    # 2. Binarize strip
    bin_img = binarize_strip(stripe, output_dir, base)

    # 3. Connected components
    components = find_connected_components(bin_img)

    # 4. Largest horizontal component = bottom of grid
    grid_comp, _ = find_largest_horizontal_extent(components)

    # 5. Lowest points per column
    line_points = extract_lowest_points_per_column(grid_comp)

    # 6. Trend analysis
    lowest_left, lowest_right = analyze_line_trend(
        line_points,
        bin_img,
        output_dir,
        base)

    # 7. Optional debug: save points + mark component
    if debug:
        save_line_points(line_points, bin_img, output_dir, base)
        mark_component(bin_img, grid_comp, output_dir, base)

    # 8. Compute rotation angle
    angle = compute_tilt_angle(lowest_left, lowest_right)

    # 9. Rotate full image
    original_img = cv2.imread(path)
    rotated_full = rotate_image(original_img, angle)

    # 10. Binarize full image
    bin_full = binarize_full_image(rotated_full, output_dir, base)

    # 11. Find grid again on full image
    components_full = find_connected_components(bin_full)
    grid_comp_full, _ = find_largest_horizontal_extent(components_full)

    # 12. Optional debug: mark full grid
    if debug:
        mark_component(bin_full, grid_comp_full, output_dir, base + "_full")

    return bin_full, grid_comp_full, angle

