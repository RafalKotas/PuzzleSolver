import cv2
import os

from processors.common.utils import detect_puzzle_type_from_path
from processors.common.logiMix.pre_pipeline import run_logi_mix_pre_pipeline
from processors.common.ocr_digits_common import recognize_filename_digits
from processors.common.logiMix.common_preprocessing import (
    find_largest_component,
    extract_largest_component_region
)


from processors.piramids.logiMix.debug import (
    debug_digit_groups,
    debug_grid_cells,
    debug_rows,
    debug_stars
)

from processors.piramids.logiMix.ocr_digits import group_digits_around_grid

from processors.piramids.logiMix.ocr_board import (
    find_grid_cells,
    complete_grid,
    group_cells_into_rows,
    compute_grid_size,
    assign_digits_to_grid,
    ocr_digit_groups
)

from processors.piramids.logiMix.ocr_stars import find_stars, star_area

def process_piramids_logimix(path, debug=True):
    puzzle_type = detect_puzzle_type_from_path(path)

    # Angle from the outer edges of the grid (the filename angle only as a fallback)
    pre = run_logi_mix_pre_pipeline(path, puzzle_type, debug, angle_source="grid")

    rotated_bin_img_cleaned = pre["rotated_bin_img_cleaned"]
    rotated_filename_components = pre["rot_filename_components"]
    white_frame_rot = pre["white_frame_rot"]
    rot_components = pre["rot_components"]
    digits_sorted = pre["digits_sorted"]
    output_dir = pre["output_dir"]
    base = pre["base"]
    year = pre["year"]
    month = pre["month"]
    puzzle_id = pre["puzzle_id"]

    # FILENAME # 1st property
    # two_rule="diagonal": a 2 is recognized by its diagonal stroke (ocr_two.has_two_diagonal),
    # not by the wide bottom rows, which also fit a bold 3 / 5;
    # four_rule="columns_not_8": a digit with the two loops of an 8 is not a 4
    filename = recognize_filename_digits(rotated_bin_img_cleaned, digits_sorted[1:], "p", two_rule="diagonal",
                                         four_rule="columns_not_8")

    # Step 13: Identify the largest connected component in the rotated image.
    bbox, largest_mask = find_largest_component(rotated_bin_img_cleaned)
    region, offset = extract_largest_component_region(rotated_bin_img_cleaned, bbox)
    if debug:
        cv2.imwrite(os.path.join(output_dir, "step14_rotated_largest_region.png"), region)

    # Step 14 - Group digits around grid (4 groups: top, bottom, left, right)
    digit_groups = group_digits_around_grid(rot_components, white_frame_rot)

    if debug:
        debug_digit_groups(
            rotated_bin_img_cleaned,
            digit_groups,
            os.path.join(output_dir, "step15_digit_groups_colored.png")
        )

    # --- STEP 16: Detect grid cells ---
    detected_cells = find_grid_cells(rotated_bin_img_cleaned, white_frame_rot)

    # --- STEP 17: Complete the grid (n x n) and split it into rows ---
    # Cells missing because of broken lines are computed from the detected ones;
    # if the grid cannot be determined, the detected cells are grouped into rows as before.
    rows = complete_grid(detected_cells, white_frame_rot)
    if rows is None:
        rows = group_cells_into_rows(detected_cells)
        grid_cells = [dict(c, detected=True) for c in detected_cells]
    else:
        grid_cells = [cell for row in rows for cell in row]

    if debug:
        debug_grid_cells(
            rotated_bin_img_cleaned,
            detected_cells,
            os.path.join(output_dir, "STEP_16_grid_cells.png")
        )
        debug_completed_grid(
            rotated_bin_img_cleaned,
            grid_cells,
            os.path.join(output_dir, "STEP_16b_grid_completed.png")
        )

    # --- STEP 18: Compute grid size ---
    height, width = compute_grid_size(rows)

    if debug:
        debug_rows(
            rotated_bin_img_cleaned,
            rows,
            os.path.join(output_dir, "STEP_17_rows_colored.png")
        )

    # --- STEP 19: Assign digits to grid rows/columns ---
    digit_assignment = assign_digits_to_grid(rows, digit_groups, width, height)

    # --- STEP 20: OCR digit groups ---
    digit_values = ocr_digit_groups(rotated_bin_img_cleaned, digit_assignment)

    # --- STEP 21: Detect difficulty stars ---
    # Only in the area from the top left corner of the image to the top left corner of the grid;
    # pieces of a broken star are merged into one star.
    stars = find_stars(rot_components, rotated_filename_components, white_frame_rot)

    difficulty = len(stars)

    if debug:
        debug_stars(rotated_bin_img_cleaned, stars, os.path.join(output_dir, "STEP_21_stars.png"))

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
        "digitTopValues": digit_values["top"],
        "digitBottomValues": digit_values["bottom"],
        "digitLeftValues": digit_values["left"],
        "digitRightValues": digit_values["right"],
        "filename": filename,
        "puzzle_id": puzzle_id,
        # Data for the review tools (tools/piramids); not written to the puzzle JSON.
        "review": review_data(rotated_bin_img_cleaned, digits_sorted, stars, grid_cells,
                              digit_assignment, digit_values, star_area(white_frame_rot)),
    }

    return result


def debug_completed_grid(image, cells, path):
    """STEP_16b: all grid cells - detected green, computed by complete_grid orange."""
    img = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    for c in cells:
        x, y, w, h = (int(v) for v in c["bbox"])
        colour = (0, 255, 0) if c.get("detected", True) else (0, 140, 255)
        cv2.rectangle(img, (x, y), (x + w, y + h), colour, 3)
    cv2.imwrite(path, img)


def review_data(image, filename_digits, stars, cells, digit_assignment, digit_values, stars_area=None):
    """
        Everything that was read, in the coordinates of the rotated image, so a review
        tool can draw it: filename characters, stars, grid cells (+ whether each one was
        detected or computed by complete_grid) and the clue digits
        around the grid (per side: (bbox, value), or None where no digit was assigned).
    """
    def box(b):
        x, y, w, h = b
        return int(x), int(y), int(w), int(h)

    clues = {}
    for side in ("top", "bottom", "left", "right"):
        clues[side] = [None if comp is None else (box(comp["bbox"]), value)
                       for comp, value in zip(digit_assignment[side], digit_values[side])]

    return {
        "image": image,
        "filename_digits": [box(d["bbox"]) for d in filename_digits],
        "stars": [box(s["bbox"]) for s in stars],
        # (x0, y0, x1, y1): the area searched for stars
        "star_area": None if stars_area is None else tuple(int(v) for v in stars_area),
        "cells": [box(c["bbox"]) for c in cells],
        "cells_detected": [bool(c.get("detected", True)) for c in cells],
        "clues": clues,
    }
