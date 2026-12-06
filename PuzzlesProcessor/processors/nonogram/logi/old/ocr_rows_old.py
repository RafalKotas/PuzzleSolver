import cv2
import os

def detect_horizontal_lines_raw(rows_img, min_run=60):
    h, w = rows_img.shape
    ys = []

    for y in range(h):
        run = 0
        best_run = 0

        for x in range(w):
            if rows_img[y, x] == 255:
                run += 1
            else:
                best_run = max(best_run, run)
                run = 0

        best_run = max(best_run, run)

        if best_run >= min_run:
            ys.append(y)

    return ys

def debug_draw_rows_grouped_lines(rows_img, groups, output_dir):
    vis = cv2.cvtColor(rows_img, cv2.COLOR_GRAY2BGR)

    colors = [
        (0,255,255), (0,255,0), (255,0,0), (255,255,0),
        (255,0,255), (0,128,255), (128,0,255), (255,128,0)
    ]

    for i, group in enumerate(groups):
        color = colors[i % len(colors)]
        for y in group:
            cv2.line(vis, (0, y), (rows_img.shape[1] - 1, y), color, 1)

    out_dir = os.path.join(output_dir, "OCR", "rows")
    os.makedirs(out_dir, exist_ok=True)

    out_path = os.path.join(out_dir, "horizontal_lines_grouped.png")
    cv2.imwrite(out_path, vis)
    return out_path

def debug_draw_missing_rows_lines(rows_img, groups, missing_medians, output_dir):
    """
    Draws:
    - existing line groups (colored)
    - missing lines (red)
    """

    vis = cv2.cvtColor(rows_img, cv2.COLOR_GRAY2BGR)

    # Colors for existing groups
    colors = [
        (0,255,255), (0,255,0), (255,0,0), (255,255,0),
        (255,0,255), (0,128,255), (128,0,255), (255,128,0)
    ]

    # 1. Draw existing groups
    for i, group in enumerate(groups):
        color = colors[i % len(colors)]
        for y in group:
            cv2.line(vis, (0, y), (rows_img.shape[1] - 1, y), color, 1)

    # 2. Draw the missing lines (red)
    for y in missing_medians:
        cv2.line(vis, (0, y), (rows_img.shape[1] - 1, y), (0, 0, 255), 2)

    out_dir = os.path.join(output_dir, "OCR", "rows")
    os.makedirs(out_dir, exist_ok=True)

    out_path = os.path.join(out_dir, "horizontal_lines_missing_debug.png")
    cv2.imwrite(out_path, vis)

    return out_path

def compute_row_bounds_from_groups(groups_full):
    bounds = []
    for g1, g2 in zip(groups_full[:-1], groups_full[1:]):
        top = min(g1)
        bottom = max(g2)
        bounds.append((top, bottom))
    return bounds

def extract_rows(img, row_bounds, output_dir):
    paths = []

    for i, (top, bottom) in enumerate(row_bounds):
        row_dir = os.path.join(output_dir, "OCR", "rows", str(i))
        os.makedirs(row_dir, exist_ok=True)

        crop = img[top:bottom+1, :]

        out_path = os.path.join(row_dir, "row.png")
        cv2.imwrite(out_path, crop)

        paths.append(out_path)

    return paths
