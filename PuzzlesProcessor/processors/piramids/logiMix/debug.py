import cv2
import numpy as np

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

def debug_digit_groups(rotated_img, groups, out_path):
    dbg = cv2.cvtColor(rotated_img.copy(), cv2.COLOR_GRAY2BGR)

    colors = {
        "visible_from_top":    (0,   0, 255),   # red
        "visible_from_bottom": (0, 255,   0),   # green
        "visible_from_left":   (255, 0,   0),   # blue
        "visible_from_right":  (0, 255, 255)    # yellow
    }

    for group_name, comps in groups.items():
        color = colors[group_name]

        for comp in comps:
            mask = comp["mask"]   # binary mask of the component (same size as rotated_img)

            ys, xs = np.where(mask > 0)
            for (yy, xx) in zip(ys, xs):
                dbg[yy, xx] = color

    cv2.imwrite(out_path, dbg)

def debug_grid_cells(rotated_img, cells, out_path):
    dbg = cv2.cvtColor(rotated_img.copy(), cv2.COLOR_GRAY2BGR)

    for cell in cells:
        x, y, w, h = cell["bbox"]
        cv2.rectangle(dbg, (x, y), (x + w, y + h), (0, 255, 0), 2)

    cv2.imwrite(out_path, dbg)

def debug_rows(rotated_img, rows, out_path):
    dbg = cv2.cvtColor(rotated_img.copy(), cv2.COLOR_GRAY2BGR)

    colors = [
        (0, 0, 255),     # red
        (0, 255, 0),     # green
        (255, 0, 0),     # blue
        (0, 255, 255),   # yellow
        (255, 0, 255),   # magenta
        (255, 255, 0)    # cyan
    ]

    for i, row in enumerate(rows):
        color = colors[i % len(colors)]
        for cell in row:
            x, y, w, h = cell["bbox"]
            cv2.rectangle(dbg, (x, y), (x + w, y + h), color, 2)

    cv2.imwrite(out_path, dbg)

def debug_stars(rotated_img, stars, out_path):
    dbg = cv2.cvtColor(rotated_img.copy(), cv2.COLOR_GRAY2BGR)

    for comp in stars:
        x, y, w, h = comp["bbox"]
        cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 0, 255), 2)

    cv2.imwrite(out_path, dbg)
