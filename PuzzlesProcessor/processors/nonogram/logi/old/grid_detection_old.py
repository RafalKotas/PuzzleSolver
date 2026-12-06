import cv2
import os

def mark_component(bin_img, component, output_dir, base_name):
    """
        Colors the selected component yellow and saves it as step3.
    """
    color = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for (y, x) in component:
        color[y, x] = (0, 255, 255)  # yellow

    out_path = os.path.join(output_dir, f"{base_name}_step3_grid_marked.png")
    cv2.imwrite(out_path, color)
    # print(f"Saved grid component: {out_path}")

def mark_grid_corner_points(bin_img, grid_comp, output_dir, base_name, tolerance=25):
    """
        Marks three characteristic points of the grid:
        🔵 high_then_left  = (min Y ± tol → min X)
        🔴 left_then_high  = (min X ± tol → max Y)
        🟢 start_point     = (red.x, blue.y)
    """

    # We replace (y, x) with (x, y)
    points = [(x, y) for (y, x) in grid_comp]

    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)

    # --- Blue point: topmost (min_y ± tol), then leftmost ---
    top_band = [p for p in points if min_y <= p[1] <= min_y + tolerance]
    high_then_left = min(top_band, key=lambda p: p[0])  # min X

    # --- Red point: leftmost (min_x ± tol), then topmost ---
    left_band = [p for p in points if min_x <= p[0] <= min_x + tolerance]
    left_then_high = min(left_band, key=lambda p: p[1])  # min Y

    # --- Green point: intersection of X red and Y blue ---
    start_point = (left_then_high[0], high_then_left[1])

    #print("\n=== Grid feature points (with tolerance) ===")
    #print(f"🔵 high_then_left  (min Y ± tol → min X): {high_then_left}")
    #print(f"🔴 left_then_high  (min X ± tol → min Y): {left_then_high}")
    #print(f"🟢 start_point     (red x, blue y): {start_point}")

    # --- Draw points ---
    color = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    def draw_point(img, point, col):
        x, y = point
        r = 4
        for dy in range(-r, r+1):
            for dx in range(-r, r+1):
                yy = y + dy
                xx = x + dx
                if 0 <= yy < img.shape[0] and 0 <= xx < img.shape[1]:
                    img[yy, xx] = col

    draw_point(color, start_point, (0, 255, 0))      # 🟢  green
    draw_point(color, left_then_high, (0, 0, 255))   # 🔴 red
    draw_point(color, high_then_left, (255, 0, 0))   # 🔵 blue

    out_path = os.path.join(output_dir, f"{base_name}_step_corner_points.png")
    cv2.imwrite(out_path, color)
    #print(f"Saved image with corner points: {out_path}")

    return start_point, left_then_high, high_then_left

def find_lowest_point(grid_comp):
    """
        Returns the point with the highest Y value (lowest).
        grid_comp has the format (y, x), so we return (x, y).
    """
    lowest = max(grid_comp, key=lambda p: p[0])  # p[0] = y
    return lowest[1], lowest[0]  # (x, y)

def find_rightmost_point(grid_comp):
    """
        Returns the point with the highest x value (rightmost).
        grid_comp has the format (y, x), so we return (x, y).
    """
    rightmost = max(grid_comp, key=lambda p: p[1])  # p[1] = x
    return rightmost[1], rightmost[0]  # (x, y)

def save_line_points(points, bin_img, output_dir, base_name):
    """
        Marks line points on the image and saves them as step4_line_points.png
    """
    color = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for (x, y) in points:
        color[y, x] = (0, 0, 255)  # red point

    out_path = os.path.join(output_dir, f"{base_name}_step4_line_points.png")
    cv2.imwrite(out_path, color)
    # print(f"Grid line points saved: {out_path}")