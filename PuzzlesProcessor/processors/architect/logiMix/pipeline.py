import cv2
import os

from processors.common.logiMix.common_preprocessing import (
    find_largest_component,
    extract_largest_component_region
)
from processors.common.utils import detect_puzzle_type_from_path
from processors.common.logiMix.pre_pipeline import run_logi_mix_pre_pipeline
from processors.common.ocr_digits_common import recognize_filename_digits


from processors.architect.logiMix.debug import (
    debug_stars_bbox,
    debug_digit_bboxes,
    debug_fill_cell_backgrounds,
    debug_grid_numbering,
    debug_grid_numbering_on_filled_background,
    debug_houses_on_binary
)

from processors.architect.logiMix.ocr_digits import (
    filter_digit_components,
    split_digits,
    ocr_top_digits,
    ocr_left_digits
)

from processors.architect.logiMix.ocr_stars import content_box, find_stars

from processors.architect.logiMix.ocr_board import (
    find_architect_cells,
    sort_cells_into_grid,
    complete_grid,
    detect_houses_in_backgrounds,
    find_cell_backgrounds,
    attach_backgrounds_to_grid,
    build_architect_board
)

# Filename: a digit narrower than this (px), i.e. at most 24 px wide, is 1.
# Measured: 1 is ~23 px wide, the other digits 37-41 px (the old limit 22 let a 1
# of 22-24 px through, and its vertical stem then made it a 4).
FILENAME_ONE_WIDTH_LIMIT = 25

def get_architect_params(puzzle_id):
    # tanksInRows / tanksInColumns digits sizes ranges.
    # Measured clue digits: "6" puzzles 1: ~30 x 100, others ~55 x 98-101 px;
    # other puzzles 1: ~24 x 75, others 41-48 x 74-76 px. The limits leave a margin for
    # the rotation (nearest neighbour) and thicker / thinner print; components far from
    # the grid are dropped in split_digits (CLUE_MAX_GAP), so wider limits are safe.
    if puzzle_id in ["6", "6_edited"]:
        digit_min_w = 22
        digit_max_w = 70
        digit_min_h = 85
        digit_max_h = 115

        cell_min_size = 120
        cell_max_size = 155

        bg_min_size = 120
        bg_max_size = 155
    else:
        digit_min_w = 18
        digit_max_w = 58
        digit_min_h = 65
        digit_max_h = 90

        cell_min_size = 100
        cell_max_size = 130

        bg_min_size = 100
        bg_max_size = 130

    return {
        "digit_min_w": digit_min_w,
        "digit_max_w": digit_max_w,
        "digit_min_h": digit_min_h,
        "digit_max_h": digit_max_h,
        "cell_min_size": cell_min_size,
        "cell_max_size": cell_max_size,
        "bg_min_size": bg_min_size,
        "bg_max_size": bg_max_size,
    }


def process_architect_logi_mix(path, debug=True):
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
    filename = recognize_filename_digits(rotated_bin_img_cleaned, digits_sorted[1:], "a",
                                         max_one_width=FILENAME_ONE_WIDTH_LIMIT)

    # Step 13: Identify the largest connected component in the rotated image.
    bbox, largest_mask = find_largest_component(rotated_bin_img_cleaned)
    region, offset = extract_largest_component_region(rotated_bin_img_cleaned, bbox)
    if debug:
        cv2.imwrite(os.path.join(output_dir, "step14_rotated_largest_region.png"), region)

    # Step 14: OCR tanksInRows & tanksInColumns
    params = get_architect_params(puzzle_id)
    bbox, largest_mask = find_largest_component(rotated_bin_img_cleaned)
    region, offset = extract_largest_component_region(rotated_bin_img_cleaned, bbox)

    region_left, region_top = bbox[0], bbox[1]

    digit_components = filter_digit_components(
        rot_components,
        min_w=params["digit_min_w"],
        max_w=params["digit_max_w"],
        min_h=params["digit_min_h"],
        max_h=params["digit_max_h"],
    )
    region_right, region_bottom = bbox[0] + bbox[2], bbox[1] + bbox[3]
    top_digits, left_digits = split_digits(digit_components, region_left, region_top,
                                           region_right, region_bottom)

    tanks_in_columns = ocr_top_digits(rotated_bin_img_cleaned, top_digits)
    tanks_in_rows = ocr_left_digits(rotated_bin_img_cleaned, left_digits)

    debug_digit_bboxes(
        rotated_bin_img_cleaned,
        top_digits,
        left_digits,
        os.path.join(output_dir, "STEP_15_digit_bboxes.png")
    )

    # Step 15: Detect difficulty stars – only outside the box around the grid, the clues and the ID;
    # pieces of a broken star are merged first (find_stars)
    content = content_box(bbox, top_digits, left_digits, digits_sorted)
    stars, rejected_stars = find_stars(rot_components, rotated_filename_components, content)
    difficulty = len(stars)

    debug_stars_bbox(
        rotated_bin_img_cleaned,
        stars,
        os.path.join(output_dir, "STEP_16_stars_bbox.png")
    )

    # Step 16: Detect architect cells (large black squares)
    cells, inv, labels = find_architect_cells(
        region,
        min_size=params["cell_min_size"],
        max_size=params["cell_max_size"],
    )
    if debug:
        cv2.imwrite(os.path.join(output_dir, "step17_inv.png"), inv)

    backgrounds = find_cell_backgrounds(
        inv,
        min_size=params["bg_min_size"],
        max_size=params["bg_max_size"],
    )

    # Step 17: Sort cells into grid
    # complete_grid replaces sort_cells_into_grid: also reconstructs cells hidden by broken grid lines
    grid = complete_grid(cells, region.shape)

    if debug:
        debug_grid_numbering(region, grid, os.path.join(output_dir, "step18_grid_numbering.png"))

    height = len(grid)
    width = len(grid[0])

    if debug:
        filled = debug_fill_cell_backgrounds(
            inv,
            labels,
            cells,
            os.path.join(output_dir, "step17b_cell_backgrounds_filled.png")
        )
        debug_grid_numbering_on_filled_background(
            filled,
            grid,
            os.path.join(output_dir, "step18c_grid_numbering_on_background.png")
        )

    attach_backgrounds_to_grid(grid, backgrounds)

    # Step 18: Detect houses inside cells (on normal binary image)
    house_results = detect_houses_in_backgrounds(region, grid, output_dir, debug)

    debug_houses_on_binary(
        region,
        grid,
        house_results,
        os.path.join(output_dir, "STEP_19_houses_on_binary.png")
    )

    # Step 19: Build board based on grid and house_results list
    board = build_architect_board(grid, house_results)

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
        "tanksInRows": tanks_in_rows,
        "tanksInColumns": tanks_in_columns,
        "filename": filename,
        "puzzle_id": puzzle_id,
        # Data for the review tools (tools/architect); not written to the puzzle JSON.
        "review": review_data(rotated_bin_img_cleaned, digits_sorted, stars, top_digits, left_digits,
                              (region_left, region_top), grid, house_results, content, rejected_stars),
    }

    return result


def review_data(image, filename_digits, stars, top_digits, left_digits, offset, grid, house_results,
                content=None, rejected_stars=()):
    """
        Boxes of everything that was read, in the coordinates of the rotated image,
        so a review tool can draw them: filename digits, stars, clue digits (sorted
        the same way as tanksInColumns / tanksInRows), cells and houses, the box
        around the puzzle content and the star candidates rejected inside it.
    """
    ox, oy = offset

    def box(b, dx=0, dy=0):
        x, y, w, h = b
        return int(x) + dx, int(y) + dy, int(w), int(h)

    houses = []
    for res in house_results:
        bg = grid[res["r"]][res["c"]].get("background")
        if bg is None:
            continue
        bx, by, _, _ = bg["bbox"]
        houses += [box(h["bbox"], ox + bx, oy + by) for h in res["houses"]]

    return {
        "image": image,
        "filename_digits": [box(d["bbox"]) for d in filename_digits],
        "stars": [box(s["bbox"]) for s in stars],
        "column_digits": [box(d["bbox"]) for d in sorted(top_digits, key=lambda d: d["bbox"][0])],
        "row_digits": [box(d["bbox"]) for d in sorted(left_digits, key=lambda d: d["bbox"][1])],
        "cells": [[box(c["bbox"], ox, oy) for c in row] for row in grid],
        "synthetic_cells": [box(c["bbox"], ox, oy) for row in grid for c in row if c.get("synthetic")],
        "houses": houses,
        "content_box": None if content is None else tuple(int(v) for v in content),   # (x0, y0, x1, y1)
        "rejected_stars": [box(s["bbox"]) for s in rejected_stars],
    }