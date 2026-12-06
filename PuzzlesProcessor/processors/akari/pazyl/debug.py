import os
import cv2
from processors.akari.pazyl.preprocessing import (
    TEMPLATE_PATH,
    compute_mse
)
from processors.common.ocr_board_common import resize_to_smallest

def save_debug_binary(bin_img, out_dir, step_name="step1_binary.png"):
    """
    Saves binary image to debug directory.
    """

    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, step_name), bin_img)

def debug_white_cells(bin_img, cells, out_path):
    """
    Saves debug image with bounding boxes around detected white cells.
    """

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for cell in cells:
        x, y, w, h = cell["bbox"]
        cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 255, 0), 2)

    cv2.imwrite(out_path, dbg)

def debug_centroids(bin_img, cells, unique_x, unique_y, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    # draw all centroids
    for cell in cells:
        x, y, w, h = cell["bbox"]
        cx = int(x + w/2)
        cy = int(y + h/2)
        cv2.circle(dbg, (cx, cy), 4, (0, 0, 255), -1)

    # draw unique X lines
    for ux in unique_x:
        cv2.line(dbg, (int(ux), 0), (int(ux), dbg.shape[0]), (0, 255, 0), 1)

    # draw unique Y lines
    for uy in unique_y:
        cv2.line(dbg, (0, int(uy)), (dbg.shape[1], int(uy)), (255, 0, 0), 1)

    cv2.imwrite(out_path, dbg)

def debug_grid(bin_img, grid, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            if cell is None:
                continue

            x, y, w, h = cell["bbox"]
            cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 255, 255), 2)
            cv2.putText(dbg, f"{r},{c}", (x+5, y+20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 2)

    cv2.imwrite(out_path, dbg)

def debug_full_grid(bin_img, full_grid, out_path):
    """
    Draws both white and black Akari cells on one debug image.
    White cells = green rectangle
    Black cells = blue rectangle
    """

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    rows = len(full_grid)
    cols = len(full_grid[0])

    for r in range(rows):
        for c in range(cols):
            cell = full_grid[r][c]
            if cell is None:
                continue

            x, y, w, h = cell["bbox"]

            # white cell → digit == "-" (or no digit field)
            if "digit" not in cell or cell["digit"] == "-":
                color = (0, 255, 0)   # green
            else:
                color = (255, 0, 0)   # blue

            cv2.rectangle(dbg, (x, y), (x+w, y+h), color, 2)

            # optional: draw digit label
            if "digit" in cell:
                cv2.putText(
                    dbg,
                    str(cell["digit"]),
                    (x + 5, y + 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    color,
                    2
                )

    cv2.imwrite(out_path, dbg)

def debug_cells_templates(bin_img, full_grid, out_dir):
    """
    For each cell, creates a separate folder containing:
    - crop.png: the cropped cell region from the board
    - best.txt: the character with the lowest MSE (best match)
    - best_template.png: the template image corresponding to the best match
    """

    os.makedirs(out_dir, exist_ok=True)

    rows = len(full_grid)
    cols = len(full_grid[0])

    for r in range(rows):
        for c in range(cols):
            cell = full_grid[r][c]
            if cell is None:
                continue

            x, y, w, h = cell["bbox"]
            roi = bin_img[y:y+h, x:x+w]

            cell_dir = os.path.join(out_dir, f"r{r}_c{c}")
            os.makedirs(cell_dir, exist_ok=True)

            # crop save
            cv2.imwrite(os.path.join(cell_dir, "crop.png"), roi)

            best_digit = None
            best_mse = float("inf")
            best_tmpl_img = None

            for digit in ["0", "1", "2", "3", "4", "X"]:
                tmpl_path = os.path.join(TEMPLATE_PATH, f"{digit}.png")
                tmpl = cv2.imread(tmpl_path, cv2.IMREAD_GRAYSCALE)
                if tmpl is None:
                    continue

                roi_resized, tmpl_resized = resize_to_smallest(roi, tmpl)
                mse = compute_mse(roi_resized, tmpl_resized)

                if mse < best_mse:
                    best_mse = mse
                    best_digit = digit
                    best_tmpl_img = tmpl_resized

            # best_digit(text) save to best.txt
            with open(os.path.join(cell_dir, "best.txt"), "w", encoding="utf-8") as f:
                f.write(f"best_digit={best_digit}\n")
                f.write(f"mse={best_mse}\n")

            # best_template(image) save to best_template.png
            if best_tmpl_img is not None:
                cv2.imwrite(os.path.join(cell_dir, "best_template.png"), best_tmpl_img)