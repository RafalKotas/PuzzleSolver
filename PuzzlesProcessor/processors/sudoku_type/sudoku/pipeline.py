import os
import cv2
import numpy as np

from processors.common.utils import detect_puzzle_type_from_path
from processors.common.logiMix.pre_pipeline import run_logi_mix_pre_pipeline
from processors.common.logiMix.common_preprocessing import find_largest_component
from processors.common.ocr_digits_common import recognize_filename_digits
from processors.common.logiMix.ocr_difficulty import filter_star_components

from processors.sudoku_type.sudoku.ocr_board import (
    find_sudoku_cells,
    fill_missing_lines,
    sort_sudoku_cells,
    extract_sudoku_board,
    group_positions,
    extract_white_digit_component,
    pad_digit_to_square,
    unpad_digit
)

from processors.sudoku_type.sudoku.debug import (
    debug_sudoku_cells,
    debug_sudoku_rows,
    draw_reconstructed_lines,
    debug_digit_components_and_remove_holes,
    print_sudoku,
    show_scaled
)

def process_sudokus_logimix(path, debug=True):

    # TODO - configuration
    compare_manually_with_reconstructed_sudoku = False

    puzzle_type = detect_puzzle_type_from_path(path)

    pre = run_logi_mix_pre_pipeline(path, puzzle_type, debug)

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

    # FILENAME
    filename = recognize_filename_digits(rotated_bin_img_cleaned, digits_sorted[1:], "s")

    # DIFFICULTY
    stars = filter_star_components(rot_components, rotated_filename_components)
    difficulty = len(stars)

    # --- SUDOKU BOARD DETECTION ---
    cells = find_sudoku_cells(rotated_bin_img_cleaned, white_frame_rot)

    # global bbox
    largest = find_largest_component(rotated_bin_img_cleaned)
    lx, ly, lw, lh = largest[0]
    global_x_min = lx
    global_y_min = ly
    global_x_max = lx + lw
    global_y_max = ly + lh

    # group X/Y
    xs = [c["bbox"][0] for c in cells]  # left X of each cell
    ys = [c["bbox"][1] for c in cells]  # top Y of each cell

    x_groups_raw = group_positions(xs)
    y_groups_raw = group_positions(ys)

    # fill missing grid lines
    x_lines = fill_missing_lines(x_groups_raw, expected_count=10)
    y_lines = fill_missing_lines(y_groups_raw, expected_count=10)

    # reconstruct grid
    reconstructed = draw_reconstructed_lines(
        rotated_bin_img_cleaned,
        x_lines, y_lines,
        global_x_min, global_x_max,
        global_y_min, global_y_max
    )

    if debug:
        cv2.imwrite(os.path.join(output_dir, "step_14_sudoku_reconstructed_grid.png"), reconstructed)

    # --- STEP: detect cells again on reconstructed grid ---
    cells2 = find_sudoku_cells(reconstructed, white_frame_rot)

    if debug:
        debug_sudoku_cells(reconstructed, cells2,
                           os.path.join(output_dir, "step_15_sudoku_cells_reconstructed.png"))

    # --- STEP: sort into 9x9 rows ---
    rows = sort_sudoku_cells(cells2)

    if debug:
        debug_sudoku_rows(reconstructed, rows,
                          os.path.join(output_dir, "step_16_sudoku_rows_reconstructed.png"))

    # --- STEP: fill digit holes + debug ---
    dbg_root = os.path.join(output_dir, "step_17_digit_debug")
    if debug:

        os.makedirs(dbg_root, exist_ok=True)

        for r_idx, row in enumerate(rows):
            for c_idx, cell in enumerate(row):
                x, y, w, h = cell["bbox"]

                crop = reconstructed[y:y + h, x:x + w]

                digit_crop, dx, dy, dw, dh = extract_white_digit_component(crop)
                if digit_crop is None:
                    continue

                white = np.sum(digit_crop == 255)
                if white < 2000:
                    continue

                # --- CELL DEBUG FOLDER ---
                cell_dir = os.path.join(dbg_root, f"r{r_idx}_c{c_idx}")
                os.makedirs(cell_dir, exist_ok=True)

                # --- STEP 1: padding + square normalization ---
                padded, meta = pad_digit_to_square(digit_crop, margin=5)

                # --- STEP 2–4: background, hole detection, hole removal ---
                clean_digit = debug_digit_components_and_remove_holes(
                    padded,
                    cell_dir,
                    f"r{r_idx}_c{c_idx}",
                    max_area=1000,
                    max_w=30,
                    max_h=30
                )

                # --- STEP 5: restore original digit size ---
                restored = unpad_digit(clean_digit, meta)
                cv2.imwrite(os.path.join(cell_dir, "6_restored.png"), restored)

                # --- STEP 6: INSERT CLEAN DIGIT BACK INTO GRID ---
                # place the digit back at its original position (dx, dy)
                restored_resized = cv2.resize(restored, (dw, dh), interpolation=cv2.INTER_NEAREST)

                # extract the cell region
                cell_region = reconstructed[y:y + h, x:x + w]

                # insert the digit at its original offset inside the cell
                cell_region[dy:dy + dh, dx:dx + dw] = restored_resized

                # write back into reconstructed grid
                reconstructed[y:y + h, x:x + w] = cell_region

    # --- FINAL SUDOKU ---
    cv2.imwrite(os.path.join(output_dir, "step_18_sudoku_final_clean.png"), reconstructed)

    # --- STEP: detect cells AGAIN on final cleaned grid ---
    cells3 = find_sudoku_cells(reconstructed, white_frame_rot)

    if debug:
        debug_sudoku_cells(
            reconstructed,
            cells3,
            os.path.join(output_dir, "step_19_sudoku_cells_final_clean.png")
        )

    # --- STEP: sort into 9x9 rows AGAIN ---
    rows_final = sort_sudoku_cells(cells3)

    if debug:
        debug_sudoku_rows(
            reconstructed,
            rows_final,
            os.path.join(output_dir, "step_20_sudoku_rows_final_clean.png")
        )

    # --- STEP: extract board (OCR-ready) ---
    board = extract_sudoku_board(reconstructed, rows_final, output_dir)

    print("filename: ", filename)
    print("difficulty: ", difficulty)
    print_sudoku(board)

    # compare detected board with reconstructed sudoku image
    if compare_manually_with_reconstructed_sudoku:
        show_scaled(reconstructed)

    result = {
        "path": path,
        "output_dir": output_dir,
        "base": base,
        "source": "logiMix",
        "year": year,
        "month": month,
        "difficulty": difficulty,
        "height": len(board),
        "width": len(board[0]),
        "board": board,
        "filename": filename,
        "puzzle_id": puzzle_id
    }

    return result