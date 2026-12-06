import cv2
import os
import numpy as np
from processors.sudoku_type.sudoku.ocr_board import disconnect_diagonal_connections

def debug_sudoku_cells(img, cells, out_path):
    dbg = cv2.cvtColor(img.copy(), cv2.COLOR_GRAY2BGR)

    for i, cell in enumerate(cells):
        x, y, w, h = cell["bbox"]
        cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 255, 0), 3)
        cv2.putText(dbg, str(i), (x+5, y+40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0,255,0), 2)

    cv2.imwrite(out_path, dbg)

def debug_sudoku_rows(img, rows, out_path):
    dbg = cv2.cvtColor(img.copy(), cv2.COLOR_GRAY2BGR)

    for r_idx, row in enumerate(rows):
        for c_idx, cell in enumerate(row):
            x, y, w, h = cell["bbox"]
            cv2.rectangle(dbg, (x, y), (x+w, y+h), (0, 0, 255), 3)
            cv2.putText(dbg, f"{r_idx},{c_idx}", (x+5, y+40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0,0,255), 2)

    cv2.imwrite(out_path, dbg)

def debug_digit_components_and_remove_holes(
        padded_digit, out_dir, name,
        max_area=60, max_w=20, max_h=20):
    """
    Tworzy debug obrazki i usuwa tylko prawdziwe małe dziury.
    """

    h, w = padded_digit.shape

    # maski
    black_mask = (padded_digit == 0).astype(np.uint8)

    # connected components na czarnych pikselach
    num, labels, stats, _ = cv2.connectedComponentsWithStats(black_mask)

    # --- 1. zapis padded digit ---
    cv2.imwrite(os.path.join(out_dir, "1_padded.png"), padded_digit)

    # --- 2. znajdź tło (największy czarny komponent) ---
    areas = [(i, stats[i][cv2.CC_STAT_AREA]) for i in range(1, num)]
    background_label = max(areas, key=lambda x: x[1])[0]

    # --- 3. dziury (debug) ---
    dbg_holes = cv2.cvtColor(padded_digit, cv2.COLOR_GRAY2BGR)
    orange = (16, 163, 237)

    for i in range(1, num):
        if i == background_label:
            continue
        dbg_holes[labels == i] = orange

    cv2.imwrite(os.path.join(out_dir, "3_holes.png"), dbg_holes)

    # --- 4. usuwanie dziur ---
    result = padded_digit.copy()
    removed_mask = np.zeros_like(result, dtype=np.uint8)

    for i in range(1, num):
        if i == background_label:
            continue

        x, y, bw, bh, area = stats[i]

        if area <= max_area or bw <= max_w or bh <= max_h:
            result[labels == i] = 255
            removed_mask[labels == i] = 255

    cv2.imwrite(os.path.join(out_dir, "4_removed_holes.png"), result)

    # --- 5. maska usuniętych dziur ---
    dbg_removed = cv2.cvtColor(padded_digit, cv2.COLOR_GRAY2BGR)
    dbg_removed[removed_mask == 255] = (255, 255, 255)
    cv2.imwrite(os.path.join(out_dir, "5_removed_mask.png"), dbg_removed)

    return result


def draw_reconstructed_lines(img, x_lines, y_lines,
                             global_x_min, global_x_max,
                             global_y_min, global_y_max,
                             thickness=8):
    """
    Draws thick white lines for each X and Y group.
    Uses global min/max to ensure full-length lines.
    """
    out = img.copy()

    # vertical lines
    for x in x_lines:
        cv2.rectangle(out,
                      (x, global_y_min),
                      (x + thickness, global_y_max),
                      255, -1)

    # horizontal lines
    for y in y_lines:
        cv2.rectangle(out,
                      (global_x_min, y),
                      (global_x_max, y + thickness),
                      255, -1)

    return out

def print_sudoku(board):
    """
    Ładnie wypisuje planszę sudoku z pionowymi kreskami i poziomymi separatorami.
    board: lista 9x9 z cyframi lub 0 dla pustych pól
    """

    print("-" * 44)
    for r in range(9):
        row = board[r]

        # budujemy wiersz
        line = []
        for c in range(9):
            val = row[c]
            if val == 0:
                line.append("   ")   # empty field
            else:
                line.append(f" {val} ")

        print("|".join(line) + "|")

        # separator między wierszami
        print("-" * 36)

def show_scaled(img, window_name="Sudoku reconstructed", max_width=800):
    h, w = img.shape[:2]

    if w > max_width:
        scale = max_width / w
        new_w = int(w * scale)
        new_h = int(h * scale)
        img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

    cv2.imshow(window_name, img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

