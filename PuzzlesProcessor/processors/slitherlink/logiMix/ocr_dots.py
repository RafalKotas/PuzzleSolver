import cv2
import numpy as np
from processors.slitherlink.logiMix.debug import debug_grid_dots_full
import os

# Grid dot size. Most dots are 38-42 px, but in parts of some scans they come out
# 1-2 px lower (2023/11/51: 39-40 x 36-37 px, same ink), so the lower limit is 33.
# The w/h ratio keeps thin strokes (a "1", line pieces) out.
DOT_MIN_SIZE = 33
DOT_MAX_SIZE = 50
DOT_MIN_RATIO = 0.8
DOT_MAX_RATIO = 1.25

# Row / column grouping: values closer than this part of the dot pitch belong to one
# row (column). The old fixed 10 px split a slightly tilted row when its middle dots
# were missing (2023/11/51: y 1567-1570 on the right, 1581-1583 on the left).
LINE_GAP_PART = 0.5
DEFAULT_PITCH = 160


def find_grid_dots(region_bin, offset):
    """
    Detect grid dots inside the extracted puzzle region.
    Only components matching the expected LogiMix dot size (DOT_MIN_SIZE..DOT_MAX_SIZE,
    roughly round) are considered valid grid dots. Returned coordinates are
    offset-adjusted to match the full rotated image.
    """

    ox, oy = offset

    num, labels, stats, centroids = cv2.connectedComponentsWithStats(region_bin)

    dots = []

    for i in range(1, num):
        x, y, w, h, area = stats[i]
        cx, cy = centroids[i]

        # LogiMix grid dots have a characteristic size and are roughly round.
        if (DOT_MIN_SIZE <= w <= DOT_MAX_SIZE and DOT_MIN_SIZE <= h <= DOT_MAX_SIZE
                and DOT_MIN_RATIO <= w / h <= DOT_MAX_RATIO):
            dots.append({
                "bbox": (x + ox, y + oy, w, h),
                "center": (int(cx + ox), int(cy + oy))
            })

    return dots

def filter_dots_inside_margin_bbox(dots, margin_bbox):
    """
    Split dots into two groups:
    - dots_inside: dots whose centroid lies inside the margin bounding box
    - dots_outside: dots outside the margin (noise, X-marks, stray dots)
    """
    x_min, y_min, x_max, y_max = margin_bbox

    inside = []
    outside = []

    for d in dots:
        cx, cy = d["center"]

        if x_min <= cx <= x_max and y_min <= cy <= y_max:
            inside.append(d)
        else:
            outside.append(d)

    return inside, outside

def clean_grid_dots(dots, bin_img, out_dir,
                    min_dx=120, min_dy=120,
                    dx_ratio_tol=0.15, dy_ratio_tol=0.15):
    """
    Clean and validate grid dots using multiple geometric filters:
    1. Group dots by Y (rows).
    2. Sort each row by X (columns).
    3. Filter out dots with too small dx (remove X-marks/noise).
    4. Filter out rows with too small dy (remove noise rows).
    5. Apply dx ratio filtering (remove distant/invalid dots).
    6. Apply dy ratio filtering (remove distant/invalid rows).
    7. Flatten final groups into a clean dot list.
    8. Identify removed dots for debugging.
    """

    # 1. Group by Y (rows).
    groups_y = group_dots_by_y(dots)

    # 2. Sort rows by X.
    groups_xy = sort_groups_by_x(groups_y)

    # 3. Filter rows by dx (remove X-marks).
    groups_dx = filter_groups_by_dx(groups_xy, min_dx=min_dx)

    # 4. Filter rows by dy (remove noise).
    groups_dy = filter_groups_by_dy(groups_dx, min_dy=min_dy)

    # 5. dx ratio filtering.
    groups_dx2 = filter_groups_by_dx_ratio(groups_dy,
                                           min_dx=min_dx,
                                           max_dx=min_dx+80,
                                           ratio_tol=dx_ratio_tol)

    # 6. dy ratio filtering.
    groups_final = filter_groups_by_dy_ratio(groups_dx2,
                                             min_dy=min_dy,
                                             max_dy=min_dy+80,
                                             ratio_tol=dy_ratio_tol)

    # 7. Flatten final groups.
    dots_clean = flatten_groups(groups_final)

    # 8. Identify removed dots.
    clean_set = {id(d) for d in dots_clean}
    dots_removed = [d for d in dots if id(d) not in clean_set]

    # 9. Debug visualization.
    debug_grid_dots_full(bin_img, dots_clean, dots_removed,
                         os.path.join(out_dir, "step13_7_rot_grid_dots_clean.png"))

    # dots_removed_count = len(dots_removed)
    #
    # if dots_removed_count > 0:
    #     print("DOTS CLEAN:", len(dots_clean), "DOTS REMOVED:", dots_removed_count)

    return dots_clean, dots_removed

def group_dots_by_y(dots):
    """
    Group dots into rows based on their Y-coordinates.
    The smallest Y-differences indicate dots belonging to the same row.
    A threshold is computed to decide when a new row begins.
    """

    # Sort dots by Y.
    dots_sorted = sorted(dots, key=lambda d: d["center"][1])
    ys = [d["center"][1] for d in dots_sorted]

    # Compute Y-differences between consecutive dots.
    diffs = [ys[i+1] - ys[i] for i in range(len(ys)-1)]

    # Smallest differences correspond to dots within the same row.
    small_diffs = sorted(diffs)[:10]
    base_step = max(small_diffs)

    # Threshold for row separation.
    threshold = base_step + 20

    groups = []
    current_group = [dots_sorted[0]]

    for i in range(1, len(dots_sorted)):
        dy = ys[i] - ys[i-1]

        if dy <= threshold:
            current_group.append(dots_sorted[i])
        else:
            groups.append(current_group)
            current_group = [dots_sorted[i]]

    groups.append(current_group)
    return groups


def sort_groups_by_x(groups):
    sorted_groups = []
    for group in groups:
        group_sorted = sorted(group, key=lambda d: d["center"][0])
        sorted_groups.append(group_sorted)
    return sorted_groups

def collect_all_x(rows_dots):
    xs = []
    for row in rows_dots:
        for d in row:
            xs.append(d["center"][0])  # d = (x,y)
    return xs

def unique_sorted(values):
    return sorted(list(set(values)))

def group_x_into_columns(xs_unique, max_gap=10):
    col_groups = []
    current = [xs_unique[0]]

    for i in range(1, len(xs_unique)):
        if xs_unique[i] - xs_unique[i-1] <= max_gap:
            current.append(xs_unique[i])
        else:
            col_groups.append(current)
            current = [xs_unique[i]]

    col_groups.append(current)
    return col_groups

def compute_col_centers(col_groups):
    col_centers = []
    for group in col_groups:
        col_centers.append(int(np.median(group)))
    return col_centers

def collect_all_y(rows_dots):
    ys = []
    for row in rows_dots:
        for d in row:
            ys.append(d["center"][1])
    return ys

def group_y_into_rows(ys_unique, max_gap=10):
    row_groups = []
    current = [ys_unique[0]]

    for i in range(1, len(ys_unique)):
        if ys_unique[i] - ys_unique[i-1] <= max_gap:
            current.append(ys_unique[i])
        else:
            row_groups.append(current)
            current = [ys_unique[i]]

    row_groups.append(current)
    return row_groups

def dot_pitch(rows_dots, axis):
    """
    Typical distance between neighbouring grid dots:
      axis=0 (x): median dx between neighbours inside the rows,
      axis=1 (y): median dy between the median y of consecutive rows.
    A missing dot gives a double step, but the median ignores the few of them.
    """
    if axis == 0:
        steps = [row[i + 1]["center"][0] - row[i]["center"][0]
                 for row in rows_dots for i in range(len(row) - 1)]
    else:
        ys = sorted(np.median([d["center"][1] for d in row]) for row in rows_dots if row)
        steps = [ys[i + 1] - ys[i] for i in range(len(ys) - 1)]
    steps = [s for s in steps if s > 0]
    return float(np.median(steps)) if steps else DEFAULT_PITCH


def line_max_gap(rows_dots, axis, part=LINE_GAP_PART):
    """max_gap for group_x_into_columns (axis=0) / group_y_into_rows (axis=1)."""
    return part * dot_pitch(rows_dots, axis)


def compute_row_centers(row_groups):
    row_centers = []
    for group in row_groups:
        row_centers.append(int(np.median(group)))
    return row_centers

def generate_grid_points(col_centers, row_centers):
    grid_points = []
    for y in row_centers:
        for x in col_centers:
            grid_points.append((x, y))
    return grid_points

def generate_cells(col_centers, row_centers):
    cells = []
    for r in range(len(row_centers)-1):
        for c in range(len(col_centers)-1):
            top_left = (col_centers[c],     row_centers[r])
            top_right = (col_centers[c+1],   row_centers[r])
            bottom_left = (col_centers[c],     row_centers[r+1])
            bottom_right = (col_centers[c+1],   row_centers[r+1])
            cells.append((top_left, top_right, bottom_left, bottom_right))
    return cells

def crop_inner_square(bin_img, top_left, top_right, bottom_left, bottom_right, margin=25):
    xq_min = top_left[0] + margin
    xq_max = top_right[0] - margin
    yq_min = top_left[1] + margin
    yq_max = bottom_left[1] - margin

    cell_inner = bin_img[yq_min:yq_max, xq_min:xq_max]
    return cell_inner, (xq_min, yq_min, xq_max, yq_max)

def filter_inner_components(cell_inner):
    components, labels = find_white_components(cell_inner)

    kept = []
    removed = []

    for comp in components:
        if comp["area"] >= 300:
            kept.append(comp)
        else:
            removed.append(comp)

    return kept, removed, labels

def filter_groups_by_dx(groups, min_dx=120):
    cleaned = []

    for group in groups:
        if not group:
            cleaned.append([])
            continue

        filtered = []
        last_x = None

        for d in group:
            x, y = d["center"]

            if last_x is None:
                filtered.append(d)
                last_x = x
                continue

            dx = x - last_x

            # too close → likely an 'X' or noise
            if dx < min_dx:
                continue

            filtered.append(d)
            last_x = x

        cleaned.append(filtered)

    return cleaned

def filter_groups_by_dy(groups, min_dy=120):
    rows = []
    for g in groups:
        if len(g) == 0:
            continue
        ys = [d["center"][1] for d in g]
        y_med = int(np.median(ys))
        rows.append((y_med, g))

    rows_sorted = sorted(rows, key=lambda x: x[0])

    cleaned = []
    last_y = None

    for y_med, g in rows_sorted:
        if last_y is None:
            cleaned.append(g)
            last_y = y_med
            continue

        dy = y_med - last_y

        if dy < min_dy:
            continue

        cleaned.append(g)
        last_y = y_med

    return cleaned

def filter_groups_by_dx_ratio(groups, min_dx=120, max_dx=200, ratio_tol=0.15):
    cleaned = []

    for group in groups:
        if len(group) <= 1:
            continue

        group_sorted = sorted(group, key=lambda d: d["center"][0])

        dxs = []
        for i in range(1, len(group_sorted)):
            dx = group_sorted[i]["center"][0] - group_sorted[i-1]["center"][0]
            if min_dx <= dx <= max_dx:
                dxs.append(dx)

        avg_dx = sum(dxs) / len(dxs) if dxs else 168

        filtered = []
        last_x = group_sorted[0]["center"][0]
        filtered.append(group_sorted[0])

        for i in range(1, len(group_sorted)):
            x = group_sorted[i]["center"][0]
            dx = x - last_x

            ratio = dx / avg_dx
            frac = ratio % 1.0
            dist = min(frac, 1.0 - frac)

            if dist <= ratio_tol:
                filtered.append(group_sorted[i])
                last_x = x

        cleaned.append(filtered)

    return cleaned

def filter_groups_by_dy_ratio(groups, min_dy=120, max_dy=200, ratio_tol=0.15):
    rows = []
    for g in groups:
        if len(g) == 0:
            continue
        ys = [d["center"][1] for d in g]
        y_med = int(np.median(ys))
        rows.append((y_med, g))

    rows_sorted = sorted(rows, key=lambda x: x[0])

    dys = []
    for i in range(1, len(rows_sorted)):
        dy = rows_sorted[i][0] - rows_sorted[i-1][0]
        if min_dy <= dy <= max_dy:
            dys.append(dy)

    avg_dy = sum(dys) / len(dys) if dys else 168

    cleaned = []
    last_y = rows_sorted[0][0]
    cleaned.append(rows_sorted[0][1])

    for i in range(1, len(rows_sorted)):
        y_med, g = rows_sorted[i]
        dy = y_med - last_y

        ratio = dy / avg_dy
        frac = ratio % 1.0
        dist = min(frac, 1.0 - frac)

        if dist <= ratio_tol:
            cleaned.append(g)
            last_y = y_med

    return cleaned

def flatten_groups(groups):
    flat = []
    for g in groups:
        for d in g:
            flat.append(d)
    return flat

def find_white_components(cell_img):
    # binary image: 0 = black, 255 = white
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(cell_img)
    components = []

    for i in range(1, num_labels):  # skip background
        x, y, w, h, area = stats[i]
        components.append({
            "bbox": (x, y, w, h),
            "area": area,
            "label": i
        })

    return components, labels

def is_digit_component(comp, min_area=1250):
    return comp["area"] >= min_area

def filter_cell_components(cell_img, cell_bbox):
    components, labels = find_white_components(cell_img)

    kept = []
    removed = []

    for comp in components:

        # 1. keep digit components
        if is_digit_component(comp):
            kept.append(comp)
            continue

        # 2. if the component lies entirely outside the central square → remove it
        if component_is_outside_center_square(comp, cell_bbox, margin=25):
            removed.append(comp)
            continue

        # 3. everything else is removed as well
        removed.append(comp)

    return kept, removed, labels

def paste_inner_digits(dbg, cell_inner, inner_bbox, kept):
    xq_min, yq_min, xq_max, yq_max = inner_bbox

    for comp in kept:
        x, y, w, h = comp["bbox"]
        digit_crop = cell_inner[y:y+h, x:x+w]

        dbg[yq_min + y : yq_min + y + h,
            xq_min + x : xq_min + x + w] = cv2.cvtColor(digit_crop, cv2.COLOR_GRAY2BGR)

def component_is_outside_center_square(comp, cell_bbox, margin=25):
    x_min, y_min, x_max, y_max = cell_bbox

    cx_min = x_min + margin
    cx_max = x_max - margin
    cy_min = y_min + margin
    cy_max = y_max - margin

    x, y, w, h = comp["bbox"]

    # iterate over all pixels of the component
    for px in range(x, x + w):
        for py in range(y, y + h):

            # 1. TOP LEFT CORNER
            if (x_min < px < cx_min) and (y_min < py < cy_min):
                continue

            # 2. TOP MIDDLE
            if (cx_min < px < cx_max) and (y_min < py < cy_min):
                continue

            # 3. TOP RIGHT CORNER
            if (cx_max < px < x_max) and (y_min < py < cy_min):
                continue

            # 4. MIDDLE LEFT
            if (x_min < px < cx_min) and (cy_min < py < cy_max):
                continue

            # 5. MIDDLE RIGHT
            if (cx_max < px < x_max) and (cy_min < py < cy_max):
                continue

            # 6. BOTTOM LEFT CORNER
            if (x_min < px < cx_min) and (cy_max < py < y_max):
                continue

            # 7. BOTTOM MIDDLE
            if (cx_min < px < cx_max) and (cy_max < py < y_max):
                continue

            # 8. BOTTOM RIGHT CORNER
            if (cx_max < px < x_max) and (cy_max < py < y_max):
                continue

            # if the pixel does NOT match any of the 8 regions,
            # it lies inside the central square → component is NOT outside
            return False

    # if all pixels were in the 8 outer regions → component is outside the central square
    return True