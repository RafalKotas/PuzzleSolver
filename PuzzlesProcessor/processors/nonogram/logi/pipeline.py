"""
Logi / LogiMix nonogram: scanned image -> row and column clue sequences.

Pipeline overview:
  1. Preprocessing – straighten the scan and binarize it (ink = white, paper = black),
     then find the grid: the widest connected component, which includes the board
     together with the lines of both clue areas.
  2. Areas – from the grid's characteristic points, cut out four areas:
       - stars   (top-left corner)  -> difficulty,
       - columns (above the board)  -> column clues,
       - rows    (left of the board) -> row clues,
       - id      (below the board)  -> puzzle name, e.g. 'o11539'.
  3. OCR – read the difficulty, the puzzle name and the clue sequences.
  4. Validation – sanity checks on the result
     (e.g. the sum of all row clues must equal the sum of all column clues).

Images are passed between steps in memory. Intermediate images are written
to output/... only when save_images=True (by default: the same as debug).
"""

import os

import cv2

from processors.common.debug_images import DebugImages
from processors.common.logiMix.path_parser import parse_logi_mix_path
from processors.nonogram.logi.clue_sequences import COLUMNS, ROWS, read_clue_sequences
from processors.nonogram.logi.grid_detection import (
    draw_corner_points,
    find_grid_corner_points,
    find_lowest_point,
    find_rightmost_point,
)
from processors.nonogram.logi.ocr_filename import read_filename
from processors.nonogram.logi.ocr_misc import detect_difficulty_from_stars
from processors.nonogram.logi.preprocessing import preprocess_image
from processors.nonogram.logi.sections_extraction import (
    extract_columns_area,
    extract_id_area,
    extract_rows_area,
    extract_stars_area,
)
from utils import build_output_path, validate_nonogram_sequences


def process_single_logi_nonogram(path, debug: bool = True, save_images: bool | None = None):
    """
        Processes one scanned nonogram and returns a result dict
        (the fields used in the JSON plus "validation").

        debug       – print intermediate values
        save_images – save intermediate images to output/...; None = same as debug
    """
    if save_images is None:
        save_images = debug

    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Cannot load file: {path}")

    output_dir = build_output_path(path)
    images = DebugImages(output_dir, enabled=save_images)
    base = os.path.splitext(os.path.basename(path))[0]
    year, month, puzzle_id = parse_logi_mix_path(path)

    # 1. Preprocessing: straighten + binarize the scan, find the grid component
    bin_full, grid_comp = preprocess_image(img, base, images)

    # 2. Areas: cut out stars / columns / rows / id using the grid's corner points
    areas = extract_areas(bin_full, grid_comp, base, images)

    # 3. OCR
    #    - difficulty: number of star-sized components in the stars area
    #    - filename:   characters below the board matched against templates
    #    - sequences:  grid lines split each clue area into cells,
    #                  digits in each cell are grouped into numbers and recognized
    difficulty = detect_difficulty_from_stars(areas["stars"])
    filename = read_filename(areas["id"], images) if areas["id"] is not None else None
    column_sequences = read_clue_sequences(areas["columns"], COLUMNS, images, debug)
    row_sequences = read_clue_sequences(areas["rows"], ROWS, images, debug)

    result = {
        "path": path,
        "output_dir": output_dir,
        "base": base,
        "year": year,
        "month": month,
        "puzzle_id": puzzle_id,
        "difficulty": difficulty,
        "filename": filename,
        "height": len(row_sequences),
        "width": len(column_sequences),
        "rowSequences": row_sequences,
        "columnSequences": column_sequences,
    }

    # 4. Validation: consistency checks on the recognized sequences
    result["validation"] = validate_nonogram_sequences(result)
    print_validation(result["validation"], output_dir)

    return result


def extract_areas(bin_full, grid_comp, base, images):
    """
        Cuts the four areas out of the binarized image.
        Returns a dict of images: "stars", "rows", "columns", "id" ("id" may be None).

        Characteristic points of the grid (x, y):
            start_point     – top-left corner of the stars area
            left_then_high  – top-left corner of the row clues
            high_then_left  – top-left corner of the column clues
            lowest_point    – bottom edge of the grid (the ID is below it)
            rightmost_point – right edge of the grid
    """
    start_point, left_then_high, high_then_left = find_grid_corner_points(grid_comp)
    lowest_point = find_lowest_point(grid_comp)
    rightmost_point = find_rightmost_point(grid_comp)

    areas = {
        "stars": extract_stars_area(bin_full, start_point, left_then_high, high_then_left),
        "rows": extract_rows_area(bin_full, left_then_high, high_then_left, lowest_point),
        "columns": extract_columns_area(bin_full, left_then_high, high_then_left, rightmost_point),
        "id": extract_id_area(bin_full, grid_comp),
    }

    if images.enabled:
        images.save(f"{base}_full_step_corner_points.png",
                    draw_corner_points(bin_full, start_point, left_then_high, high_then_left))
        for name, area in areas.items():
            if area is not None:
                images.save(os.path.join("OCR", f"{name}_area.png"), area)

    return areas


def print_validation(validation, output_dir):
    """Prints the validation result (OK or the list of errors)."""
    print(f"\n[VALIDATION] - {output_dir}")
    if validation["valid"]:
        print("  OK — sequences are consistent.")
    else:
        print("  ERRORS:")
        for err in validation["errors"]:
            print("   -", err)
