import cv2
import os
import numpy as np
from processors.nonogram.pazyl.preprocessing import (
    find_nonogram_grid_bounds,
    find_white_components,
    split_row_col_clues,
    group_by_coordinate
)
from processors.nonogram.pazyl.ocr_digits_pazyl import classify_number_template

def process_single_nonogram_pazyl(path, debug=False):
    """
    Full processing pipeline for internet nonograms (e.g. pazyl).
    Much simpler than the logi/logiMix pipeline:
    - no rotation
    - no grid detection
    - no spacing reconstruction
    - digits are clean and uniform
    """

    # 0. Load image
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Cannot load file: {path}")

    base = os.path.splitext(os.path.basename(path))[0]
    output_dir = os.path.join("output/nonogram/pazyl", base)
    os.makedirs(output_dir, exist_ok=True)

    # ============================================================
    # 1. Detect grid bounds (beige squares)
    # ============================================================
    bounds = find_nonogram_grid_bounds(img)
    if bounds is None:
        raise RuntimeError("Cannot detect beige grid area")

    x_min, x_max, y_min, y_max = bounds

    if debug:
        # Draw rectangle around grid
        dbg = img.copy()
        cv2.rectangle(dbg, (x_min, y_min), (x_max, y_max), (0, 0, 255), 2)
        cv2.imwrite(os.path.join(output_dir, "debug_grid_bounds.png"), dbg)

        # Save cropped grid area
        grid_crop = img[y_min:y_max + 1, x_min:x_max + 1]
        cv2.imwrite(os.path.join(output_dir, "debug_grid_crop.png"), grid_crop)

        # Save row clues area
        row_clues_crop = img[y_min:y_max + 1, 0:x_min]
        cv2.imwrite(os.path.join(output_dir, "debug_row_clues_area.png"), row_clues_crop)

        # Save column clues area
        col_clues_crop = img[0:y_min, x_min:x_max + 1]
        cv2.imwrite(os.path.join(output_dir, "debug_column_clues_area.png"), col_clues_crop)

    # ============================================================
    # 2. Detect all white components (digits)
    # ============================================================
    comps = find_white_components(img)

    if debug:
        print(f"[DEBUG] Found {len(comps)} white components")

    # ============================================================
    # 3. Split into row clues and column clues
    # ============================================================
    row_clues, col_clues = split_row_col_clues(comps, x_min, y_min)

    if debug:
        print("\n[DEBUG] Raw column clue components:")
        for i, c in enumerate(col_clues):
            (cx, cy) = c["centroid"]
            (x, y, w, h) = c["bbox"]
            print(f"  #{i:02d}: centroid=({cx},{cy}), bbox=({x},{y},{w},{h}), size={w}x{h}")

    if debug:
        print(f"[DEBUG] Row clues: {len(row_clues)}")
        print(f"[DEBUG] Column clues: {len(col_clues)}")

    # ============================================================
    # 4. Group row clues by Y, column clues by X
    # ============================================================
    row_groups = group_by_coordinate(row_clues, axis="y", tol=3)
    col_groups = group_by_coordinate(col_clues, axis="x", tol=3)

    if debug:
        print(f"[DEBUG] Row groups: {len(row_groups)}")
        print(f"[DEBUG] Column groups: {len(col_groups)}")

    # ============================================================
    # Save row clues into folders: rows/<row_index>/number_k.png
    # ============================================================

    rows_dir = os.path.join(output_dir, "rows")
    os.makedirs(rows_dir, exist_ok=True)

    for row_idx, group in enumerate(row_groups, start=0):
        row_folder = os.path.join(rows_dir, str(row_idx))
        os.makedirs(row_folder, exist_ok=True)

        # sort digits left-to-right
        group_sorted = sorted(group, key=lambda c: c["centroid"][0])

        num_idx = 0
        for comp in group_sorted:
            digit_img = comp["img"]

            # skip empty clue (all white)
            if np.all(digit_img == 255):
                continue

            h, w = digit_img.shape
            if w < 5 or h < 10:
                continue

            out_path = os.path.join(row_folder, f"number_{num_idx}.png")
            cv2.imwrite(out_path, digit_img)
            num_idx += 1

    # ============================================================
    # Save column clues into folders: columns/<col_index>/number_k.png
    # ============================================================

    cols_dir = os.path.join(output_dir, "columns")
    os.makedirs(cols_dir, exist_ok=True)

    for col_idx, group in enumerate(col_groups, start=0):
        col_folder = os.path.join(cols_dir, str(col_idx))
        os.makedirs(col_folder, exist_ok=True)

        group_sorted = sorted(group, key=lambda c: c["centroid"][1])

        num_idx = 0
        for comp in group_sorted:
            digit_img = comp["img"]

            # skip empty clue (all white)
            if np.all(digit_img == 255):
                continue

            h, w = digit_img.shape

            # skip tiny noise components
            if w < 5 or h < 10:
                continue

            out_path = os.path.join(col_folder, f"number_{num_idx}.png")
            cv2.imwrite(out_path, digit_img)
            num_idx += 1

    # ============================================================
    # 5. OCR digits inside each row group
    # ============================================================

    row_sequences = []
    for group in row_groups:
        seq = []
        group_sorted = sorted(group, key=lambda c: c["centroid"][0])

        for comp in group_sorted:
            digit_img = comp["img"]

            # skip empty clue
            if np.all(digit_img == 255):
                continue

            h, w = digit_img.shape
            if w < 5 or h < 10:
                continue

            digit = classify_number_template(digit_img)
            seq.append(digit)

        row_sequences.append(seq)

    # ============================================================
    # 6. OCR digits inside each column group
    # ============================================================

    columns_sequences = []
    for group in col_groups:
        seq = []
        group_sorted = sorted(group, key=lambda c: c["centroid"][1])

        for comp in group_sorted:
            digit_img = comp["img"]

            # skip empty clue
            if np.all(digit_img == 255):
                continue

            h, w = digit_img.shape
            if w < 5 or h < 10:
                continue

            digit = classify_number_template(digit_img)
            seq.append(digit)

        columns_sequences.append(seq)

    # ============================================================
    # 7. Save JSON summary
    # ============================================================
    result = {
        "path": path,
        "output_dir": output_dir,
        "base": base,
        "rowSequences": row_sequences,
        "columnSequences": columns_sequences,
        "height": len(row_sequences),
        "width": len(columns_sequences),
        "grid_bounds": {
            "x_min": x_min,
            "x_max": x_max,
            "y_min": y_min,
            "y_max": y_max
        }
    }

    if debug:
        print("\n[DEBUG] rowSequences:")
        for i, seq in enumerate(row_sequences):
            print(f"  Row {i}: {seq}")

        print("\n[DEBUG] columnSequences:")
        for i, seq in enumerate(columns_sequences):
            print(f"  Column {i}: {seq}")

    return result
