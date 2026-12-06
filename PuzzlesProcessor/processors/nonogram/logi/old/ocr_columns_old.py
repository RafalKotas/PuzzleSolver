import os
import cv2

def detect_vertical_lines_raw(cols_img, min_run=60):
    """
        Returns a list x where the given column contains
        a vertical run of white pixels of length at least min_run (without any gaps).
    """
    h, w = cols_img.shape
    xs = []

    for x in range(w):
        run = 0
        best_run = 0

        for y in range(h):
            if cols_img[y, x] == 255:
                run += 1
            else:
                best_run = max(best_run, run)
                run = 0

        best_run = max(best_run, run)

        if best_run >= min_run:
            xs.append(x)

    return xs

def debug_draw_columns_grouped_lines(cols_img, groups, output_dir):
    vis = cv2.cvtColor(cols_img, cv2.COLOR_GRAY2BGR)

    colors = [
        (0,255,255), (0,255,0), (255,0,0), (255,255,0),
        (255,0,255), (0,128,255), (128,0,255), (255,128,0)
    ]

    for i, group in enumerate(groups):
        color = colors[i % len(colors)]
        for x in group:
            cv2.line(vis, (x, 0), (x,cols_img.shape[0] - 1), color, 1)

    out_dir = os.path.join(output_dir, "OCR", "columns")
    os.makedirs(out_dir, exist_ok=True)

    out_path = os.path.join(out_dir, "vertical_lines_grouped.png")
    cv2.imwrite(out_path, vis)
    return out_path

def debug_draw_missing_columns_lines(cols_img, groups, missing_medians, output_dir):
    """
    Draws:
        - existing line groups (colored)
        - missing lines (red)
    """

    vis = cv2.cvtColor(cols_img, cv2.COLOR_GRAY2BGR)

    # Colors for existing groups
    colors = [
        (0,255,255), (0,255,0), (255,0,0), (255,255,0),
        (255,0,255), (0,128,255), (128,0,255), (255,128,0)
    ]

    # 1. Draw existing groups
    for i, group in enumerate(groups):
        color = colors[i % len(colors)]
        for x in group:
            cv2.line(vis, (x, 0), (x, cols_img.shape[0] - 1), color, 1)

    # 2. Draw missing lines (red)
    for x in missing_medians:
        cv2.line(vis, (x, 0), (x, cols_img.shape[0] - 1), (0, 0, 255), 2)

    out_dir = os.path.join(output_dir, "OCR", "columns")
    os.makedirs(out_dir, exist_ok=True)

    out_path = os.path.join(out_dir, "vertical_lines_missing_debug.png")
    cv2.imwrite(out_path, vis)

    return out_path

def compute_column_bounds_from_groups(groups):
    """
        Returns a list of (left_x, right_x) for each column.
        Column i = the area between group i and group i+1.
    """

    bounds = []

    for i in range(len(groups) - 1):
        left = max(groups[i]) + 1
        right = min(groups[i+1]) - 1

        if right >= left:
            bounds.append((left, right))

    return bounds

def extract_columns(cols_img, bounds, output_dir):
    paths = []

    for i, (left, right) in enumerate(bounds):
        col_dir = os.path.join(output_dir, "OCR", "columns", str(i))
        os.makedirs(col_dir, exist_ok=True)

        crop = cols_img[:, left:right+1]

        out_path = os.path.join(col_dir, "column.png")
        cv2.imwrite(out_path, crop)

        paths.append(out_path)

    return paths