import cv2
import os

from processors.akari.pazyl.properties import (
    extract_filename,
    extract_puzzle_id,
    DIFFICULTY_MAP
)

from processors.akari.pazyl.preprocessing import (
    binarize_akari_pazyl,
    find_white_cells,
    compute_unique_centroids,
    sort_cells_into_grid,
    fill_missing_cells,
    build_board_from_full_grid
)

from processors.akari.pazyl.debug import (
    save_debug_binary,
    debug_white_cells,
    debug_centroids,
    debug_grid,
    debug_full_grid,
    debug_cells_templates
)

from processors.common.json_output import save_puzzle_json


def process_akari_pazyl(path, debug=True):
    # filename without extension
    filename = extract_filename(path)
    puzzle_id = extract_puzzle_id(filename)
    difficulty = DIFFICULTY_MAP.get(puzzle_id, None)

    img = cv2.imread(path)

    base = os.path.splitext(os.path.basename(path))[0]

    output_dir = os.path.join("output", "akari", "pazyl", filename)
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: binarize
    bin_img = binarize_akari_pazyl(img)
    if debug:
        save_debug_binary(bin_img, output_dir, "step1_binary.png")

    # # Step 2: find empty cells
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

    # Step 4: Group x's and y's into grid
    cells = find_white_cells(bin_img)
    unique_x, unique_y = compute_unique_centroids(cells)

    grid = sort_cells_into_grid(cells, unique_x, unique_y)

    if debug:
        debug_grid(bin_img, grid, os.path.join(output_dir, "step4_grid.png"))

    # Step 5: fill board with missing black background cells
    full_grid = fill_missing_cells(bin_img, grid, unique_x, unique_y)

    if debug:
        debug_full_grid(
            bin_img,
            full_grid,
            os.path.join(output_dir, "step5_full_grid.png")
        )

    debug_cells_templates(
        bin_img,
        full_grid,
        os.path.join(output_dir, "cells")
    )

    # Step 6: fulfill board with empty(white) and digit cells(black)
    board = build_board_from_full_grid(full_grid)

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

    save_puzzle_json(result, "akari")

    return result
