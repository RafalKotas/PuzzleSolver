import os
import numpy as np
import cv2

def print_validation_table_headers():
    print("\n=== VALIDATION TABLE ===")
    print(
        "path".ljust(60) + "\t" +
        "puzzle_id".ljust(15) + "\t" +
        "puzzle_id_ok".ljust(12) + "\t" +

        "height".ljust(6) + "\t" +
        "exp_h".ljust(5) + "\t" +
        "width".ljust(5) + "\t" +
        "exp_w".ljust(5) + "\t" +
        "size_ok".ljust(8) + "\t" +

        "filename".ljust(10) + "\t" +
        "filename_len_ok".ljust(17) + "\t" +
        "filename_range_ok".ljust(18) + "\t" +
        "filename_consistency".ljust(21)
    )

def save_debug_image(img, out_dir, filename):
    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, filename), img)

def debug_largest_component_with_margin(bin_img, bbox, margin, out_path):
    """
    Draw the largest connected component (the puzzle grid region)
    and its margin-adjusted bounding box.
    Green = original bbox, Yellow = bbox with margin.
    """

    x, y, w, h = bbox

    x_min = x + margin
    y_min = y + margin
    x_max = x + w - margin
    y_max = y + h - margin

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    # Original bbox (green).
    cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 255, 0), 2)

    # Margin-adjusted bbox (yellow).
    cv2.rectangle(dbg, (x_min, y_min), (x_max, y_max), (0, 255, 255), 2)

    cv2.imwrite(out_path, dbg)

    return x_min, y_min, x_max, y_max

def debug_grid_dots(bin_img, dots, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for d in dots:
        x, y, w, h = d["bbox"]
        cv2.rectangle(dbg, (x, y), (x+w, y+h), (255, 0, 255), 2)

    cv2.imwrite(out_path, dbg)

def debug_dots_vs_margin(bin_img, dots, margin_bbox, out_path):
    """
    Visualize grid dots relative to the margin bounding box.
    Cyan = dots inside margin, Red = dots outside margin (removed).
    """

    x_min, y_min, x_max, y_max = margin_bbox
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    # Draw margin bbox (yellow).
    cv2.rectangle(dbg, (x_min, y_min), (x_max, y_max), (0, 255, 255), 2)

    for d in dots:
        cx, cy = d["center"]
        x, y, w, h = d["bbox"]

        inside = (x_min <= cx <= x_max) and (y_min <= cy <= y_max)

        if inside:
            # Dot inside margin → cyan.
            cv2.rectangle(dbg, (x, y), (x+w, y+h), (255, 255, 0), 3)
            cv2.circle(dbg, (cx, cy), 3, (255, 255, 0), -1)
        else:
            # Dot outside margin → red with cross.
            cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 0, 255), 2)
            cv2.line(dbg, (x, y), (x+w, y+h), (0, 0, 255), 2)
            cv2.line(dbg, (x+w, y), (x, y+h), (0, 0, 255), 2)

    cv2.imwrite(out_path, dbg)

def debug_grid_dots_full(bin_img, dots_clean, dots_removed, out_path):
    """
    Visualize cleaned grid dots.
    Cyan = valid dots kept after filtering.
    Removed dots are not drawn here (shown in other debug steps).
    """

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for d in dots_clean:
        x, y, w, h = d["bbox"]
        cx, cy = d["center"]

        cv2.rectangle(dbg, (x, y), (x+w, y+h), (255, 255, 0), 3)
        cv2.circle(dbg, (cx, cy), 3, (255, 255, 0), -1)

    cv2.imwrite(out_path, dbg)

def debug_grouped_dots(bin_img, rows_dots, out_path):
    """
    Visualize dots grouped into rows.
    Each row is drawn in a different color with centroid markers and indices.
    """

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    colors = [
        (255, 0, 0),   # red
        (0, 255, 0),   # green
        (0, 0, 255),   # blue
        (255, 255, 0), # cyan
        (255, 0, 255), # magenta
        (0, 255, 255), # yellow
    ]

    for r, row in enumerate(rows_dots):
        color = colors[r % len(colors)]
        for d in row:
            cx, cy = d["center"]
            x, y, w, h = d["bbox"]

            # Dot centroid.
            cv2.circle(dbg, (cx, cy), 5, color, -1)

            # Bounding box.
            cv2.rectangle(dbg, (x, y), (x+w, y+h), color, 2)

            # Index within the row.
            idx = row.index(d)
            cv2.putText(dbg, str(idx), (cx+5, cy-5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    cv2.imwrite(out_path, dbg)

def debug_column_groups(bin_img, col_groups, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    colors = [
        (255,0,0), (0,255,0), (0,0,255),
        (255,255,0), (255,0,255), (0,255,255)
    ]

    for idx, group in enumerate(col_groups):
        color = colors[idx % len(colors)]
        for x in group:
            cv2.line(dbg, (x, 0), (x, dbg.shape[0]), color, 2)

    cv2.imwrite(out_path, dbg)

def debug_row_groups(bin_img, row_groups, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    colors = [
        (255,0,0), (0,255,0), (0,0,255),
        (255,255,0), (255,0,255), (0,255,255)
    ]

    for idx, group in enumerate(row_groups):
        color = colors[idx % len(colors)]
        for y in group:
            cv2.line(dbg, (0, y), (dbg.shape[1], y), color, 2)

    cv2.imwrite(out_path, dbg)

def debug_grid_points(bin_img, grid_points, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for (x, y) in grid_points:
        cv2.circle(dbg, (x, y), 6, (0, 0, 255), 2)

    cv2.imwrite(out_path, dbg)

def debug_cells_with_inner_squares(bin_img, cells, out_path, margin=25):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    # BGR
    green_color = (0,255,0)
    bronze_color = (50, 127, 205)
    thickness = 2

    # TL - top left, TR - top right, BL - bottom left, BR - bottom right
    for (TL, TR, BL, BR) in cells:

        # square inside
        cv2.line(dbg, TL, TR, green_color, thickness)
        cv2.line(dbg, TR, BR, green_color, thickness)
        cv2.line(dbg, BR, BL, green_color, thickness)
        cv2.line(dbg, BL, TL, green_color, thickness)

        tl_inner = (TL[0] + margin, TL[1] + margin)
        tr_inner = (TR[0] - margin, TR[1] + margin)
        bl_inner = (BL[0] + margin, BL[1] - margin)
        br_inner = (BR[0] - margin, BR[1] - margin)

        cv2.line(dbg, tl_inner, tr_inner, bronze_color, thickness)
        cv2.line(dbg, tr_inner, br_inner, bronze_color, thickness)
        cv2.line(dbg, br_inner, bl_inner, bronze_color, thickness)
        cv2.line(dbg, bl_inner, tl_inner, bronze_color, thickness)

    cv2.imwrite(out_path, dbg)

def debug_cell_filter(cell_img, kept, removed, out_path):
    """
    Visualize component filtering inside a single cell.
    Green = kept components (digits),
    Red = removed components (noise, lines, corners).
    """

    dbg = cv2.cvtColor(cell_img, cv2.COLOR_GRAY2BGR)

    # Draw kept components (green).
    for comp in kept:
        x, y, w, h = comp["bbox"]
        cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 255, 0), 2)

    # Draw removed components (red).
    for comp in removed:
        x, y, w, h = comp["bbox"]
        cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 0, 255), 2)

    cv2.imwrite(out_path, dbg)

def debug_clean_grid(rotated_bin, cells, out_path,
                     crop_inner_square_fn,
                     filter_inner_components_fn):

    dbg = create_clean_grid_debug(rotated_bin)
    draw_cells_on_debug(dbg, cells)

    for (TL, TR, BL, BR) in cells:
        cell_inner, inner_bbox = crop_inner_square_fn(rotated_bin, TL, TR, BL, BR)
        kept, removed, labels = filter_inner_components_fn(cell_inner)
        paste_inner_digits(dbg, cell_inner, inner_bbox, kept)

    cv2.imwrite(out_path, dbg)

def create_clean_grid_debug(bin_img):
    h, w = bin_img.shape
    return np.zeros((h, w, 3), dtype=np.uint8)

def draw_cells_on_debug(dbg, cells):
    green = (0,255,0)
    for (TL, TR, BL, BR) in cells:
        cv2.line(dbg, TL, TR, green, 2)
        cv2.line(dbg, TR, BR, green, 2)
        cv2.line(dbg, BR, BL, green, 2)
        cv2.line(dbg, BL, TL, green, 2)


def paste_inner_digits(dbg, cell_inner, inner_bbox, kept):
    xq_min, yq_min, xq_max, yq_max = inner_bbox

    for comp in kept:
        x, y, w, h = comp["bbox"]
        digit_crop = cell_inner[y:y+h, x:x+w]

        dbg[yq_min + y : yq_min + y + h,
            xq_min + x : xq_min + x + w] = cv2.cvtColor(digit_crop, cv2.COLOR_GRAY2BGR)

def debug_stars_bbox(bin_img, stars, out_path):
    """
    Draw a single bounding box around all detected star components.
    """

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    if not stars:
        cv2.imwrite(out_path, dbg)
        return

    xs = []
    ys = []
    xe = []
    ye = []

    for comp in stars:
        x, y, w, h = comp["bbox"]
        xs.append(x)
        ys.append(y)
        xe.append(x + w)
        ye.append(y + h)

    x_min = min(xs)
    y_min = min(ys)
    x_max = max(xe)
    y_max = max(ye)

    # yellow rectangle
    cv2.rectangle(dbg, (x_min, y_min), (x_max, y_max), (0, 255, 255), 3)

    cv2.imwrite(out_path, dbg)