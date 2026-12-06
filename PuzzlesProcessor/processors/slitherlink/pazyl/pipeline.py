import cv2
import os
from processors.slitherlink.pazyl.preprocessing import find_slitherlink_cells
from processors.slitherlink.pazyl.grid_sort import sort_cells_into_grid
from processors.slitherlink.pazyl.board import build_slitherlink_board
from processors.slitherlink.pazyl.properties import (
    extract_filename,
    extract_puzzle_id,
    DIFFICULTY_MAP
)

def process_slitherlink_pazyl(path):
    img = cv2.imread(path)

    cells = find_slitherlink_cells(img)
    rows = sort_cells_into_grid(cells)

    # --- DEBUG: save all cells ---
    base = os.path.splitext(os.path.basename(path))[0]
    debug_dir = os.path.join("output", "slitherlink", "pazyl", base, "cells")
    save_debug_cells(rows, debug_dir)

    print(path)

    board = build_slitherlink_board(rows)
    filename = extract_filename(path)
    puzzle_id = extract_puzzle_id(filename)
    difficulty = DIFFICULTY_MAP.get(puzzle_id, None)

    result = {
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

    return result

def save_debug_cells(rows, out_dir):
    os.makedirs(out_dir, exist_ok=True)

    idx = 0
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            fname = f"cell_{idx}_r{r}_c{c}.png"
            cv2.imwrite(os.path.join(out_dir, fname), cell["img"])
            idx += 1
