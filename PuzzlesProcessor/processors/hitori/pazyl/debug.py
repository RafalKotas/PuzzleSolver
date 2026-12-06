import os
import cv2
from processors.common.ocr_board_common import resize_to_smallest, compute_mse
from processors.hitori.pazyl.ocr_board import classify_height_group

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

def debug_hitori_cells(bin_img, grid, templates, out_dir):
    os.makedirs(out_dir, exist_ok=True)

    for r, row in enumerate(grid):
        for c, cell in enumerate(row):
            x, y, w, h = cell["bbox"]
            roi = bin_img[y:y+h, x:x+w]

            # invert ROI so letter/digit is white on black background
            roi_inv = 255 - roi

            # determine height group
            group = classify_height_group(h)

            cell_dir = os.path.join(out_dir, f"r{r}_c{c}")
            os.makedirs(cell_dir, exist_ok=True)

            # save inverted crop
            cv2.imwrite(os.path.join(cell_dir, "crop.png"), roi_inv)

            best_label = None
            best_mse = float("inf")
            best_tmpl = None

            # search only in the correct height group
            for tmpl in templates[group]:
                tmpl_img = tmpl["img"]  # already inverted during loading

                roi_resized, tmpl_resized = resize_to_smallest(roi_inv, tmpl_img)
                mse = compute_mse(roi_resized, tmpl_resized)

                if mse < best_mse:
                    best_mse = mse
                    best_label = tmpl["label"]
                    best_tmpl = tmpl_resized

            # save debug text
            with open(os.path.join(cell_dir, "best.txt"), "w") as f:
                f.write(f"{best_label}\nMSE={best_mse}\nGroup={group}")

            # save inverted best template
            cv2.imwrite(os.path.join(cell_dir, "best_template.png"), best_tmpl)
