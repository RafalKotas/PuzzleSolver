"""
Number crossword (logiMix) - step 1: board box, rotation, difficulty stars, filename.

  1. gray image -> dark mask (Otsu): the board is the largest dark component,
  2. rotation angle from the outer edges of the board (compute_angle_from_grid_edges, as in
     piramids); when the edges cannot be fitted, from the filename (first / last digit),
  3. the gray image is rotated (canvas extended, nothing cut off) and both masks are made again:
     the dark mask -> board box, the adaptive logiMix binarization without specks
     (remove_specks) -> ink components outside the board (stars, title, filename);
     the board box of the dark mask, inverted (board_binary) -> light cells, lines and clue
     digits with their original shape (for the next steps),
  4. stars above the board at its left side (ocr_stars), filename below it (ocr_filename),
  5. grid of cells on the board binary (ocr_cells): white cells, clue cells, background,
  6. digit boxes of the clue numbers in the top-right / bottom-left quarter of each clue cell
     and their OCR (ocr_clues, the filename digit OCR),
  7. puzzle data (puzzle_data): grid rows and runs - clue, direction, sum, white cells.
Coordinates: (col, row) in grid units from (0, 0) at the top-left.
"""
import math
import os

import cv2
import numpy as np

from processors.common.logiMix.path_parser import parse_logi_mix_path
from processors.common.logiMix.common_preprocessing import (
    binarize_logi_mix,
    compute_angle_from_grid_edges,
    compute_angle_from_filename_bbox_center,
)
from processors.common.logiMix.ocr_filename import save_individual_filename_digits
from processors.common.ocr_digits_common import recognize_filename_digits

from processors.num_crossword.logiMix.ocr_board import dark_mask, find_board, board_binary
from processors.num_crossword.logiMix.ocr_stars import find_stars
from processors.num_crossword.logiMix.ocr_filename import find_filename
from processors.num_crossword.logiMix.ocr_cells import find_cells, grid_to_text
from processors.num_crossword.logiMix.ocr_clues import find_clue_digits, read_clue_numbers
from processors.num_crossword.logiMix.puzzle_data import (
    build_runs,
    check_runs,
    build_puzzle_data,
    to_json_text,
)
from processors.num_crossword.logiMix.debug import (
    debug_board_edges,
    debug_board,
    debug_stars,
    debug_filename,
    debug_cells,
    debug_clue_digits,
)

PUZZLE_TYPE = "num_crossword"
FILENAME_PREFIX = "k"
MIN_COMPONENT = 15        # px: ink components smaller than this on both sides are noise


def rotate_gray(gray, angle):
    """
    Rotates a gray image by angle degrees (same convention as rotate_image) on a canvas
    extended by the largest distance a pixel can move, filled with paper (255).
    """
    h, w = gray.shape
    margin = int(math.ceil(0.5 * max(h, w) * abs(math.sin(math.radians(angle))))) + 2
    img = cv2.copyMakeBorder(gray, margin, margin, margin, margin, cv2.BORDER_CONSTANT, value=255)
    h, w = img.shape
    m = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=255)


def remove_specks(bin_img, min_size=MIN_COMPONENT):
    """
    Removes specks (scan noise, halftone dots of the board): ink components shorter than
    min_size px on both sides. A component is kept when its width OR height reaches min_size,
    so thin characters ("1", "-") and long lines stay.
    """
    num, labels, stats, _ = cv2.connectedComponentsWithStats(bin_img)
    keep = np.zeros(num, dtype=np.uint8)
    keep[1:] = (np.maximum(stats[1:, cv2.CC_STAT_WIDTH], stats[1:, cv2.CC_STAT_HEIGHT]) >= min_size) * 255
    return keep[labels]


def ink_components(bin_img, board=None):
    """
    Ink components (255) of a binary image as dicts with "bbox", "center", "area",
    without specks and - when board is given - without the ones inside the board box.
    """
    num, labels, stats, centroids = cv2.connectedComponentsWithStats(bin_img)
    comps = []
    for i in range(1, num):
        x, y, w, h, area = (int(v) for v in stats[i])
        if max(w, h) < MIN_COMPONENT:
            continue
        cx, cy = centroids[i]
        if board is not None and board["x_min"] <= cx < board["x_max"] and board["y_min"] <= cy < board["y_max"]:
            continue
        comps.append({"bbox": (x, y, w, h), "center": (int(cx), int(cy)), "area": area})
    return comps


def board_angle(gray, debug_path=None):
    """
    Rotation angle from the board edges; fallback: the filename angle; else 0.
    Returns (angle, source).
    """
    mask = dark_mask(gray)
    details = {}
    angle = compute_angle_from_grid_edges(mask, details)
    if debug_path:
        debug_board_edges(mask, details, angle, debug_path)
    if angle is not None:
        return angle, "board"
    board, _ = find_board(mask)
    if board is not None:
        digits = find_filename(ink_components(binarize_logi_mix(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)), board), board)
        if len(digits) >= 3:
            return compute_angle_from_filename_bbox_center(digits), "filename"
    return 0.0, "none"


def process_num_crossword_logimix(path, debug=True):
    year, month, puzzle_id = parse_logi_mix_path(path)
    base = os.path.splitext(os.path.basename(path))[0]
    output_dir = os.path.join("output", PUZZLE_TYPE, "logiMix", year, month, puzzle_id)
    os.makedirs(output_dir, exist_ok=True)

    def out(name):
        return os.path.join(output_dir, name)

    gray = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2GRAY)

    # Step 1-2: board (largest dark component) and the rotation angle from its edges
    if debug:
        cv2.imwrite(out("step1_dark_mask.png"), dark_mask(gray))
    angle, angle_source = board_angle(gray, out("step2_board_edges.png") if debug else None)

    # Step 3: rotate the gray image, masks again
    rot_gray = rotate_gray(gray, angle)
    rot_dark = dark_mask(rot_gray)
    board, _ = find_board(rot_dark)
    board_bin = remove_specks(board_binary(rot_dark, board))   # board box, light = 255
    rot_bin_raw = binarize_logi_mix(cv2.cvtColor(rot_gray, cv2.COLOR_GRAY2BGR))
    rot_bin = remove_specks(rot_bin_raw)
    components = ink_components(rot_bin, board)
    if debug:
        cv2.imwrite(out("STEP_3_rotated.png"), rot_gray)
        cv2.imwrite(out("step3a_rot_binary_raw.png"), rot_bin_raw)
        cv2.imwrite(out("step3b_rot_binary.png"), rot_bin)
        cv2.imwrite(out("STEP_3c_board_binary.png"), board_bin)

    # Step 4: stars above the board at its left side
    stars, star_pieces, area = find_stars(components, board)
    difficulty = len(stars)
    if debug:
        debug_board(rot_gray, board, area, out("STEP_4_board.png"))
        debug_stars(rot_bin, star_pieces, stars, area, out("STEP_5_stars.png"))

    # Step 6: filename below the board ("k" + 5 digits)
    digits = find_filename(components, board)
    filename = (recognize_filename_digits(rot_bin, digits[1:], FILENAME_PREFIX,
                                          two_rule="diagonal", four_rule="columns_not_8")
                if len(digits) >= 2 else None)
    if debug:
        debug_filename(rot_bin, digits, filename, out("STEP_6_filename.png"))
        if digits:
            save_individual_filename_digits(rot_bin, digits, output_dir)

    # Step 7: grid of cells on the board binary - white cells, clue cells, background
    cells = find_cells(board_bin)
    if debug and cells is not None:
        debug_cells(board_bin, cells, out("STEP_7_cells.png"))
        print(f"{base}: grid {cells['cols']} x {cells['rows']} (col, row from (0, 0) to "
              f"({cells['cols'] - 1}, {cells['rows'] - 1}))")
        print(grid_to_text(cells))
        print("white:", cells["white"])
        print("clues:", cells["clues"])

    # Step 8: digit boxes of the clue numbers (top-right = across, bottom-left = down) and their OCR
    clues = read_clue_numbers(board_bin, find_clue_digits(board_bin, cells)) if cells is not None else []
    if debug and cells is not None:
        debug_clue_digits(board_bin, clues, out("STEP_8_clue_digits.png"))
        for c in clues:
            print(f"clue ({c['col']}, {c['row']}): across {c['across_value']}, down {c['down_value']}")

    # Step 9: puzzle data - grid and runs with the sums read in step 8
    runs = build_runs(cells, clues) if cells is not None else []
    run_problems = check_runs(runs, cells, clues) if cells is not None else []
    puzzle = build_puzzle_data(filename, difficulty, cells, runs) if cells is not None else None
    if debug and puzzle is not None:
        with open(out(f"{base}.json"), "w", encoding="utf-8") as f:
            f.write(to_json_text(puzzle))
        print(f"runs: {len(runs)}, problems: {len(run_problems)}")
        for problem in run_problems:
            print("  " + problem)

    return {
        "path": path,
        "output_dir": output_dir,
        "base": base,
        "source": "logiMix",
        "year": year,
        "month": month,
        "puzzle_id": puzzle_id,
        "difficulty": difficulty,
        "filename": filename,
        "board": board,
        "angle": angle,
        "angle_source": angle_source,
        "grid_size": None if cells is None else (cells["cols"], cells["rows"]),
        "white_cells": None if cells is None else cells["white"],
        "clue_cells": None if cells is None else cells["clues"],
        "puzzle": puzzle,                  # the puzzle JSON (grid + runs)
        "run_problems": run_problems,
        # Data for the review tools; not written to the puzzle JSON.
        "review": {
            "image": rot_bin,
            "board_image": board_bin,
            "board": board,
            "star_area": area,
            "stars": [s["bbox"] for s in stars],
            "filename_digits": [d["bbox"] for d in digits],
            "cells": cells,
            "clues": clues,
        },
    }
