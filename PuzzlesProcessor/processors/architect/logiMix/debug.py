import cv2

def debug_digit_bboxes(rotated_img, top_digits, left_digits, out_path):
    """
    Draws bounding boxes for digit hints:
    - green: top digits (tanksInColumns)
    - red: side digits (tanksInRows)
    """

    dbg = cv2.cvtColor(rotated_img, cv2.COLOR_GRAY2BGR)

    # TOP DIGITS (columns) – green
    for d in top_digits:
        x, y, w, h = d["bbox"]
        cv2.rectangle(
            dbg,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),  # green
            2
        )

    # SIDE DIGITS (rows) – red
    for d in left_digits:
        x, y, w, h = d["bbox"]
        cv2.rectangle(
            dbg,
            (x, y),
            (x + w, y + h),
            (0, 0, 255),  # red
            2
        )

    cv2.imwrite(out_path, dbg)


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

def debug_architect_cells(inv_img, cells, out_path):
    dbg = cv2.cvtColor(inv_img, cv2.COLOR_GRAY2BGR)

    for cell in cells:
        x, y, w, h = cell["bbox"]
        cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 255, 0), 2)

    cv2.imwrite(out_path, dbg)

def debug_fill_cell_backgrounds(inv_img, labels, cells, out_path):
    """
    Colors the background region of each detected cell.

    For every cell:
    - extract the label assigned to that cell
    - find all pixels in the inverted image that belong to this label
    - color those pixels blue in the debug image
    """

    dbg = cv2.cvtColor(inv_img, cv2.COLOR_GRAY2BGR)

    for cell in cells:
        x, y, w, h = cell["bbox"]
        label = cell["label"]

        # label map fragment corresponding to this cell
        roi_labels = labels[y:y+h, x:x+w]
        roi_dbg = dbg[y:y+h, x:x+w]

        # mask of pixels belonging to the cell's label
        mask = (roi_labels == label)

        # color those pixels blue
        roi_dbg[mask] = (255, 0, 0)

    cv2.imwrite(out_path, dbg)

    return dbg

def debug_grid_numbering(bin_img, grid, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            cx, cy = cell["centroid"]
            text = f"{r},{c}"
            cv2.putText(
                dbg,
                text,
                (int(cx), int(cy)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    cv2.imwrite(out_path, dbg)

def debug_grid_numbering_on_filled_background(filled_img, grid, out_path):
    """
    Draws row/column indices on top of the filled background image.

    filled_img – image from step 15b (blue cell backgrounds)
    grid – sorted grid of cells (r, c)
    """

    dbg = filled_img.copy()

    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            cx, cy = cell["centroid"]

            text = f"{r},{c}"

            cv2.putText(
                dbg,
                text,
                (int(cx) + 5, int(cy) + 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),   # yellow – best contrast on blue background
                2
            )

    cv2.imwrite(out_path, dbg)

def debug_houses_on_binary(bin_img, grid, house_results, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for res in house_results:
        r, c = res["r"], res["c"]
        bg = grid[r][c].get("background")
        if bg is None:
            continue

        x0, y0, w, h = bg["bbox"]

        for house in res["houses"]:
            bx, by, bw, bh = house["bbox"]

            x = x0 + bx
            y = y0 + by

            cv2.rectangle(
                dbg,
                (x, y),
                (x + bw, y + bh),
                (0, 255, 0),
                2
            )

    cv2.imwrite(out_path, dbg)
