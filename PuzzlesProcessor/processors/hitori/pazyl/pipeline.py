import cv2
import os

from processors.hitori.pazyl.properties import (
    extract_filename,
    extract_puzzle_id,
    DIFFICULTY_MAP
)
from processors.hitori.pazyl.debug import (
    save_debug_binary,
    debug_white_cells,
    debug_centroids,
    debug_hitori_cells
)
from processors.hitori.pazyl.preprocessing import (
    binarize_hitori_pazyl,
    find_white_cells,
    compute_unique_centroids
)

from processors.hitori.pazyl.ocr_board import (
    sort_cells_into_grid_hitori,
    load_all_hitori_templates,
    build_hitori_board
)

def process_hitori_pazyl(path, debug=True):
    # filename without extension
    filename = extract_filename(path)
    puzzle_id = extract_puzzle_id(filename)
    difficulty = DIFFICULTY_MAP.get(puzzle_id, None)

    img = cv2.imread(path)

    base = os.path.splitext(os.path.basename(path))[0]

    output_dir = os.path.join("output", "hitori", "pazyl", filename)
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: binarize
    bin_img = binarize_hitori_pazyl(img)
    if debug:
        save_debug_binary(bin_img, output_dir, "step1_binary.png")

    # Step 2: find empty cells
    cells = find_white_cells(bin_img)

    if debug:
        debug_white_cells(bin_img, cells, os.path.join(output_dir, "step2_white_cells.png"))

    # Step 3: find cells centroids
    unique_x, unique_y = compute_unique_centroids(cells)

    if debug:
        debug_centroids(
            bin_img,
            cells,
            unique_x,
            unique_y,
            os.path.join(output_dir, "step3_centroids.png")
        )

    # Step 4: sort into grid
    grid = sort_cells_into_grid_hitori(cells, unique_x, unique_y)

    # Step 5: load templates
    templates = load_all_hitori_templates()

    # Step 6: debug per cell
    debug_hitori_cells(bin_img, grid, templates, os.path.join(output_dir, "cells"))

    # Step 7: OCR → board
    board = build_hitori_board(grid, templates)

    result = {
        "path": path,
        "output_dir": output_dir,
        "base": base,
        "source": "pazyl",
        "year": "N/D",
        "month": "N/D",
        "difficulty": difficulty,
        "height": len(board),
        "width": len(board[0]),
        "board": board,
        "puzzle_id": puzzle_id,
        "filename": filename
    }

    print(result)

    return result