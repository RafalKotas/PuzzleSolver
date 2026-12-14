import cv2
import os

from processors.common.utils import detect_puzzle_type_from_path
from processors.common.logiMix.pre_pipeline import run_logi_mix_pre_pipeline
from processors.common.ocr_digits_common import recognize_filename_digits
from processors.common.logiMix.common_preprocessing import (find_largest_component, #158
                                                          extract_largest_component_region) #168

from processors.slitherlink.logiMix.ocr_dots import (find_grid_dots, #173
                                                     filter_dots_inside_margin_bbox, #182
                                                     clean_grid_dots, #183
                                                     group_dots_by_y, #193
                                                     sort_groups_by_x, #195
                                                     collect_all_x, #205
                                                     unique_sorted,  #206, #225
                                                     group_x_into_columns, #210
                                                     compute_col_centers, #211
                                                     collect_all_y, #224
                                                     group_y_into_rows, #226
                                                     compute_row_centers, #227
                                                     generate_grid_points, #239
                                                     generate_cells, #249
                                                     crop_inner_square, #267
                                                     filter_inner_components, #268
                                                     line_max_gap
                                                     )
from processors.slitherlink.logiMix.debug import (debug_largest_component_with_margin, #159
                                                  debug_grid_dots, #174
                                                  debug_dots_vs_margin, #175
                                                  debug_grid_dots_full, #184
                                                  debug_grouped_dots, #197
                                                  debug_column_groups, #216
                                                  debug_row_groups, #231
                                                  debug_grid_points, #241
                                                  debug_cells_with_inner_squares, #251
                                                  debug_clean_grid, #263
                                                  debug_stars_bbox
                                                  ) #278
from processors.slitherlink.logiMix.ocr_board import detect_board_from_cells, debug_board_digits
from processors.slitherlink.logiMix.ocr_stars import find_stars

def process_slither_link_logi_mix(path, debug=True):
    puzzle_type = detect_puzzle_type_from_path(path)

    pre = run_logi_mix_pre_pipeline(path, puzzle_type, debug, pad_rotation=True, clean_filename=True)

    rotated_bin_img_cleaned = pre["rotated_bin_img_cleaned"]
    rotated_filename_components = pre["rot_filename_components"]
    rot_components = pre["rot_components"]
    digits_sorted = pre["digits_sorted"]
    output_dir = pre["output_dir"]
    base = pre["base"]
    year = pre["year"]
    month = pre["month"]
    puzzle_id = pre["puzzle_id"]

    # FILENAME # 1st property
    filename = recognize_filename_digits(rotated_bin_img_cleaned, digits_sorted[1:], "w")

    dots_dir = os.path.join(output_dir, "dots")
    os.makedirs(dots_dir, exist_ok=True)

    # Step 13: Identify the largest connected component in the rotated image.
    # This component corresponds to the puzzle grid area. Add margin for safe cropping.
    bbox, largest_mask = find_largest_component(rotated_bin_img_cleaned)
    margin_bbox = debug_largest_component_with_margin(
        rotated_bin_img_cleaned,
        bbox,
        margin=50,
        out_path=os.path.join(dots_dir, "step13_1_rotated_largest_component_margin.png")
    )

    # Step 14: Crop the largest component region from the rotated image.
    # This isolates the puzzle grid from all other elements.
    region, offset = extract_largest_component_region(rotated_bin_img_cleaned, bbox)
    cv2.imwrite(os.path.join(dots_dir, "step13_2_rotated_largest_region.png"), region)

    # Step 15: Detect circular grid dots inside the extracted region.
    # These dots define the puzzle’s coordinate system (rows and columns).
    dots = find_grid_dots(region, offset)
    debug_grid_dots(rotated_bin_img_cleaned, dots, os.path.join(dots_dir, "step13_3_rotated_grid_dots.png"))
    debug_dots_vs_margin(
        rotated_bin_img_cleaned,
        dots,
        margin_bbox,
        os.path.join(dots_dir, "step13_4_rotated_grid_dots_vs_margin.png")
    )

    dots_inside, dots_outside = filter_dots_inside_margin_bbox(dots, margin_bbox)
    dots_clean, dots_removed = clean_grid_dots(dots_inside, rotated_bin_img_cleaned, dots_dir)
    debug_grid_dots_full(
        rotated_bin_img_cleaned,
        dots_clean,
        dots_removed + dots_outside,
        os.path.join(dots_dir, "step13_5_rotated_grid_dots_clean.png")
    )

    # Step 16: Remove dots outside the margin and clean noisy detections.
    # Produces a stable set of grid dots belonging only to the puzzle grid.
    rows_dots = group_dots_by_y(dots_clean)

    rows_dots = sort_groups_by_x(rows_dots)

    debug_grouped_dots(
        rotated_bin_img_cleaned,
        rows_dots,
        os.path.join(dots_dir, "step13_6_grouped_dots.png")
    )

    # Step 17: Group dots by similar Y-values to form puzzle rows.
    # Sort each row by X to ensure left-to-right ordering.
    xs = collect_all_x(rows_dots)
    xs_unique = unique_sorted(xs)

    # Step 18: Collect all X-values, cluster them into column groups, and compute column centers.
    # The number of column groups defines puzzle width.
    # max_gap = half of the dot pitch (not a fixed 10 px): a tilted column with missing dots stays one column.
    col_groups = group_x_into_columns(xs_unique, max_gap=line_max_gap(rows_dots, axis=0))
    col_centers = compute_col_centers(col_groups)

    # WIDTH # 2nd property
    width = len(col_groups) - 1

    debug_column_groups(
        rotated_bin_img_cleaned,
        col_groups,
        os.path.join(dots_dir, "step13_8_column_groups.png")
    )

    # Step 19: Collect all Y-values, cluster them into row groups, and compute row centers.
    # The number of row groups defines puzzle height.
    ys = collect_all_y(rows_dots)
    ys_unique = unique_sorted(ys)
    # max_gap = half of the dot pitch (not a fixed 10 px): a tilted row with missing dots stays one row.
    row_groups = group_y_into_rows(ys_unique, max_gap=line_max_gap(rows_dots, axis=1))
    row_centers = compute_row_centers(row_groups)

    height = len(row_groups) - 1

    debug_row_groups(
        rotated_bin_img_cleaned,
        row_groups,
        os.path.join(dots_dir, "step13_9_row_groups.png")
    )

    # Step 20: Combine row centers and column centers to generate all grid intersection points.
    # These points define the full puzzle coordinate system.
    grid_points = generate_grid_points(col_centers, row_centers)

    debug_grid_points(
        rotated_bin_img_cleaned,
        grid_points,
        os.path.join(dots_dir, "step13_10_grid_points.png")
    )

    # Step 21: Build rectangular puzzle cells from adjacent grid points.
    # Each cell corresponds to one puzzle square containing a digit or empty space.
    cells = generate_cells(col_centers, row_centers)

    debug_cells_with_inner_squares(
        rotated_bin_img_cleaned,
        cells,
        os.path.join(dots_dir, "step13_11_cells_with_inner_squares.png"),
        25
    )

    board_dir = os.path.join(output_dir, "board")
    os.makedirs(board_dir, exist_ok=True)

    # Step 22: For each cell, find the digit in the inner square and take it whole (ocr_board.cell_digit).
    # Produce a clean puzzle grid containing only digits and cell borders.
    # The whole digits (not only their part inside the inner square), as they are classified.
    debug_board_digits(rotated_bin_img_cleaned, cells, os.path.join(board_dir, "grid_clean.png"))

    # Step 23: Detect digits on board.
    board = detect_board_from_cells(rotated_bin_img_cleaned, cells, height, width)

    # Step 24: Detect difficulty stars (only in the top-left part of the background,
    # so hand-written notes around the frame are not counted).
    stars, stars_rejected = find_stars(rot_components, rotated_filename_components, pre["white_frame_rot"])
    difficulty = len(stars)

    debug_stars_bbox(
        rotated_bin_img_cleaned,
        stars,
        os.path.join(output_dir, "step24_stars_bbox.png")
    )

    # Final: Assemble puzzle metadata into a JSON structure.
    # Includes source, year, month, puzzle_id, width, height.
    # Board and filename will be added after OCR of the cleaned grid.
    result = {
        "path": path,
        "output_dir": output_dir,
        "base": base,
        "source": "logiMix",
        "year": year,
        "month": month,
        "difficulty": difficulty,
        "height": height,
        "width": width,
        "board": board,
        "filename": filename,
        "puzzle_id": puzzle_id,
        # Data for the review tools (tools/slitherlink); not written to the puzzle JSON.
        "review": review_data(rotated_bin_img_cleaned, digits_sorted, stars, dots_clean, cells),
    }

    return result


def review_data(image, filename_digits, stars, dots, cells):
    """
        Everything that was read, in the coordinates of the rotated image, so a review
        tool can draw it: filename characters, stars, grid dots and the cells
        (TL, TR, BL, BR corners, row by row - in the same order as the board).
    """
    def box(b):
        x, y, w, h = b
        return int(x), int(y), int(w), int(h)

    return {
        "image": image,
        "filename_digits": [box(d["bbox"]) for d in filename_digits],
        "stars": [box(s["bbox"]) for s in stars],
        "dots": [box(d["bbox"]) for d in dots],
        "cells": [tuple((int(px), int(py)) for px, py in cell) for cell in cells],
    }