from processors.nonogram.logi.preprocessing import preprocess_image
from processors.nonogram.logi.grid_detection import mark_grid_corner_points, find_lowest_point, find_rightmost_point
from processors.nonogram.logi.sections_extraction import (extract_stars_area,
                                                          extract_rows_sequences_area,
                                                          extract_columns_sequences_area,
                                                          extract_id_area,
                                                          )
from utils import build_output_path
from processors.nonogram.logi.ocr_misc import detect_difficulty_from_stars
from processors.nonogram.logi.ocr_filename import (
    extract_filename_characters,
    normalize_characters_for_ocr,
    ocr_filename_chars
)

from processors.nonogram.logi.ocr_common import (
    trim_edges,
    group_raw_line_pixels,
    compute_group_medians,
    compute_base_spacing,
    reconstruct_medians_with_missing_lines,
    reconstruct_missing_groups
)

from processors.common.logiMix.path_parser import parse_logi_mix_path

from processors.nonogram.logi.ocr_digits import (
    detect_digit_components_rows,
    detect_digit_components_columns,
    group_digits_into_numbers_by_y,
    group_digits_into_numbers_by_x,
    save_grouped_digits,
    classify_number,
)

from utils import validate_nonogram_sequences

import os
import cv2

def process_single_logi_nonogram(path, debug: bool = False):
    # 0. Build output directory
    output_dir = build_output_path(path)
    base = os.path.splitext(os.path.basename(path))[0]

    # Parse path
    year, month, puzzle_id = parse_logi_mix_path(path)


    # ============================================================
    # 1–12: PREPROCESSING (rotation + binarize + grid)
    # ============================================================
    bin_full, grid_comp_full, angle = preprocess_image(
        path,
        output_dir,
        debug=debug,
    )

    # ============================================================
    # 13: GRID CORNER DETECTION
    # ============================================================
    start_point, left_then_high, high_then_left = mark_grid_corner_points(
        bin_full,
        grid_comp_full,
        output_dir,
        base + "_full",
    )

    # ============================================================
    # 14: STARS EXTRACTION (difficulty)
    # ============================================================
    stars_area_path = extract_stars_area(
        bin_full,
        start_point,
        left_then_high,
        high_then_left,
        output_dir,
        base
    )

    # ============================================================
    # 15: ROWS AREA EXTRACTION
    # ============================================================
    lowest_point = find_lowest_point(grid_comp_full)

    rows_area_path = extract_rows_sequences_area(
        bin_full,
        left_then_high,
        high_then_left,
        lowest_point,
        output_dir,
        base
    )

    # ============================================================
    # 16: COLUMNS AREA EXTRACTION
    # ============================================================
    rightmost_point = find_rightmost_point(grid_comp_full)

    cols_area_path = extract_columns_sequences_area(
        bin_full,
        left_then_high,
        high_then_left,
        rightmost_point,
        output_dir,
        base
    )

    # ============================================================
    # 17: ID AREA EXTRACTION (filename)
    # ============================================================
    id_area_path = extract_id_area(
        bin_full,
        lowest_point,
        output_dir
    )

    # ============================================================
    # 18: OCR difficulty (stars)
    # ============================================================
    difficulty = None
    if stars_area_path is not None:
        stars_img = cv2.imread(stars_area_path, cv2.IMREAD_GRAYSCALE)
        difficulty = detect_difficulty_from_stars(stars_img)

    # ============================================================
    # 19: OCR filename (ID area)
    # ============================================================
    filename = None
    if id_area_path is not None:
        id_img = cv2.imread(id_area_path, cv2.IMREAD_GRAYSCALE)

        # 19.1 Extract characters
        extract_filename_characters(id_img, output_dir)

        # 19.2 Normalize characters
        chars_dir = os.path.join(output_dir, "fileNameChars")
        normalize_characters_for_ocr(chars_dir)

        # 19.3 OCR characters
        filename = ocr_filename_chars(output_dir)

    # ============================================================
    # 20: RAW LINE DETECTION + GROUPING + COLUMN CROPPING + DIGITS
    # ============================================================
    if cols_area_path is not None:
        cols_img = cv2.imread(cols_area_path, cv2.IMREAD_GRAYSCALE)

        from processors.nonogram.logi.ocr_columns import (
            detect_vertical_lines_raw,
            debug_draw_columns_grouped_lines,
            debug_draw_missing_columns_lines,
            compute_column_bounds_from_groups,
            extract_columns,
        )

        # 1. raw lines X's
        raw_xs = detect_vertical_lines_raw(cols_img, min_run=60)
        if debug:
            print("\n[DEBUG] Raw X positions:", raw_xs)

        # 2. X's groups
        groups = group_raw_line_pixels(raw_xs)
        if debug:
            print("\n[DEBUG] Column part groups:")
            for i, g in enumerate(groups):
                print(f"  Group {i}: {g}")

        # 3. group medians + spacing
        medians = compute_group_medians(groups)
        if debug:
            print("\n[DEBUG] Column part group medians:", medians)

        base_spacing, diffs = compute_base_spacing(medians)
        if debug:
            print("[DEBUG] Distances between medians:", diffs)
            print("[DEBUG] Base spacing (median):", base_spacing)

        # 4. reconstruction of medians for missing lines
        fixed_medians, missing = reconstruct_medians_with_missing_lines(
            cols_img, medians, base_spacing, tolerance=3
        )
        if debug:
            print("\n[DEBUG] Fixed medians:", fixed_medians)
            print("[DEBUG] Missing medians:", missing)

        # 5.  reconstruction of missing GROUPS (physical lines from Xs)
        groups_full = reconstruct_missing_groups(
            cols_img, groups, missing, tolerance=3, min_pixels=20
        )
        if debug:
            print("\n[DEBUG] Column groups after reconstruction:")
            for i, g in enumerate(groups_full):
                print(f"  Group {i}: {g}")

        # 6. debug line images
        missing_debug_path = debug_draw_missing_columns_lines(
            cols_img, groups_full, missing, output_dir
        )
        if debug:
            print("[DEBUG] Columns missing lines debug image:", missing_debug_path)

        grouped_debug_path = debug_draw_columns_grouped_lines(
            cols_img, groups_full, output_dir
        )
        if debug:
            print("[DEBUG] Columns grouped lines image:", grouped_debug_path)

        # 7. column bounds based on FULL groups
        column_bounds = compute_column_bounds_from_groups(groups_full)

        if debug:
            print("\n[DEBUG] Column bounds:")
            for i, (l, r) in enumerate(column_bounds):
                print(f"  Column {i}: {l}–{r}")

        # 8. columns extraction
        full_column_paths = extract_columns(cols_img, column_bounds, output_dir)

        column_numbers_all = []
        column_digit_paths_all = []
        full_column_paths_all = None

        if debug:
            print("\n[DEBUG] Saved column images:")
            for i, p in enumerate(full_column_paths):
                print(f"  Column {i}: {p}")

        # 9. digit detection + grouping into numbers + OCR by digits features
        for col_index, col_path in enumerate(full_column_paths):
            col_img = cv2.imread(col_path, cv2.IMREAD_GRAYSCALE)

            # EDGES TRIM
            col_img = trim_edges(col_img)

            # We overwrite the cleaned version
            cv2.imwrite(col_path, col_img)

            col_dir = os.path.dirname(col_path)

            components = detect_digit_components_columns(col_img)
            if debug:
                print(f"[DEBUG] Column {col_index} components:", components)

            numbers = group_digits_into_numbers_by_y(components, y_tolerance=5)

            digit_paths = save_grouped_digits(col_img, col_dir, numbers)

            column_numbers = []
            for num_idx, digit_list in enumerate(digit_paths):
                value = classify_number(digit_list)
                column_numbers.append(value)

            if debug:
                print(f"[DEBUG] Column {col_index} OCR (features):", column_numbers)

            # SAVE RESULTS
            if full_column_paths_all is None:
                full_column_paths_all = full_column_paths

            column_numbers_all.append(column_numbers)
            column_digit_paths_all.append(digit_paths)

            if debug:
                print(f"[DEBUG] Column {col_index} numbers:")
                for i, num in enumerate(digit_paths):
                    print(f"  Number {i}:")
                    for p in num:
                        print("     ", p)

    # ============================================================
    # 21: OCR COLUMN SEQUENCES
    # ============================================================

    column_sequences = column_numbers_all

    if debug:
        print("\n[DEBUG] columnSequences:")
        for i, seq in enumerate(column_sequences):
            print(f"  Column {i}: {seq}")

    width = len(column_sequences)

    # ============================================================
    # 20R: RAW LINE DETECTION + GROUPING + ROW CROPPING + DIGITS
    # ============================================================
    if rows_area_path is not None:
        rows_img = cv2.imread(rows_area_path, cv2.IMREAD_GRAYSCALE)

        from processors.nonogram.logi.ocr_rows import (
            detect_horizontal_lines_raw,
            debug_draw_rows_grouped_lines,
            debug_draw_missing_rows_lines,
            compute_row_bounds_from_groups,
            extract_rows,
        )

        # 1. raw lines Y's
        raw_ys = detect_horizontal_lines_raw(rows_img, min_run=60)
        if debug:
            print("\n[DEBUG] Raw Y positions:", raw_ys)

        # 2. Y's groups
        groups = group_raw_line_pixels(raw_ys)
        if debug:
            print("\n[DEBUG] Row part groups:")
            for i, g in enumerate(groups):
                print(f"  Group {i}: {g}")

        # 3. group medians + spacing
        medians = compute_group_medians(groups)
        if debug:
            print("\n[DEBUG] Row part group medians:", medians)

        base_spacing, diffs = compute_base_spacing(medians)
        if debug:
            print("[DEBUG] Distances between medians:", diffs)
            print("[DEBUG] Base spacing (median):", base_spacing)

        # 4. reconstruction of medians for missing lines
        fixed_medians, missing = reconstruct_medians_with_missing_lines(
            rows_img, medians, base_spacing, tolerance=3
        )
        if debug:
            print("\n[DEBUG] Fixed medians:", fixed_medians)
            print("[DEBUG] Missing medians:", missing)

        # 5. reconstruction of missing GROUPS (physical lines from Ys)
        groups_full = reconstruct_missing_groups(
            rows_img, groups, missing, tolerance=7, min_pixels=20
        )
        if debug:
            print("\n[DEBUG] Row groups after reconstruction:")
            for i, g in enumerate(groups_full):
                print(f"  Group {i}: {g}")

        # 6. debug line images
        missing_debug_path = debug_draw_missing_rows_lines(
            rows_img, groups_full, missing, output_dir
        )
        if debug:
            print("[DEBUG] Rows missing lines debug image:", missing_debug_path)

        grouped_debug_path = debug_draw_rows_grouped_lines(
            rows_img, groups_full, output_dir
        )
        if debug:
            print("[DEBUG] Rows grouped lines image:", grouped_debug_path)

        # 7. row bounds based on FULL groups
        row_bounds = compute_row_bounds_from_groups(groups_full)

        if debug:
            print("\n[DEBUG] Row bounds:")
            for i, (l, r) in enumerate(row_bounds):
                print(f"  Row {i}: {l}–{r}")

        # 8. row extraction
        full_row_paths = extract_rows(rows_img, row_bounds, output_dir)

        row_numbers_all = []
        row_digit_paths_all = []
        full_row_paths_all = None

        if debug:
            print("\n[DEBUG] Saved row images:")
            for i, p in enumerate(full_row_paths):
                print(f"  Row {i}: {p}")

        # 9. digit detection + grouping into numbers + OCR by digits features
        for row_index, row_path in enumerate(full_row_paths):

            row_img = cv2.imread(row_path, cv2.IMREAD_GRAYSCALE)

            # EDGES TRIM
            row_img = trim_edges(row_img)

            # We overwrite the cleaned version
            cv2.imwrite(row_path, row_img)

            row_dir = os.path.dirname(row_path)

            components = detect_digit_components_rows(row_img)
            if debug:
                print(f"[DEBUG] Row {row_index} components:", components)

            numbers = group_digits_into_numbers_by_x(components, x_tolerance=40)

            digit_paths = save_grouped_digits(row_img, row_dir, numbers)

            row_numbers = []
            for digit_list in digit_paths:
                value = classify_number(digit_list)
                row_numbers.append(value)

            if debug:
                print(f"[DEBUG] Row {row_index} OCR (features):", row_numbers)

            # SAVE RESULTS
            if full_row_paths_all is None:
                full_row_paths_all = full_row_paths

            row_numbers_all.append(row_numbers)
            row_digit_paths_all.append(digit_paths)

            if debug:
                print(f"[DEBUG] Row {row_index} numbers:")
                for i, num in enumerate(digit_paths):
                    print(f"  Number {i}:")
                    for p in num:
                        print("     ", p)

    # ============================================================
    # 21R: OCR ROW SEQUENCES
    # ============================================================

    row_sequences = row_numbers_all

    if debug:
        print("\n[DEBUG] rowSequences:")
        for i, seq in enumerate(row_sequences):
            print(f"  Row {i}: {seq}")

    height = len(row_sequences)

    result = {
        "path": path,
        "output_dir": output_dir,
        "base": base,

        "year": year,
        "month": month,
        "puzzle_id": puzzle_id,

        # difficulty + filename
        "difficulty": difficulty,
        "filename": filename,

        # extracted areas
        "stars_area": stars_area_path,
        "rows_area": rows_area_path,
        "cols_area": cols_area_path,
        "id_area": id_area_path,

        # ROWS
        "full_row_paths": full_row_paths,
        "row_digit_paths": row_digit_paths_all,
        "row_numbers": row_numbers,
        "rowSequences": row_sequences,
        "height": height,

        # COLUMNS
        "full_column_paths": full_column_paths_all,
        "column_digit_paths": column_digit_paths_all,
        "column_numbers": column_numbers_all,
        "columnSequences": column_sequences,
        "width": width,
    }

    validation = validate_nonogram_sequences(result)

    print(f"\n[VALIDATION] - {output_dir}")
    if validation["valid"]:
        print("  OK — sequences are consistent.")
    else:
        print("  ERRORS:")
        for err in validation["errors"]:
            print("   -", err)

    result["validation"] = validation

    return result