import cv2
import numpy as np

from processors.slitherlink.logiMix.ocr_dots import crop_inner_square, filter_inner_components
from processors.slitherlink.logiMix.ocr_digits import classify_digit
from processors.slitherlink.logiMix.debug import create_clean_grid_debug, draw_cells_on_debug

# The inner square (cell minus 25 px on each side) only FINDS the digit. The digit itself
# is then taken whole from a larger area: the cell grown by this part of its size on
# each side. A digit is ~90 px high and the inner square ~80-90 px, so when the grid is a
# little off (tilted scan) the inner square cut off the bottom of the digit and
# e.g. a 3 lost its bottom corners and was read as 2.
DIGIT_AREA_GROW = 0.25
# A component larger than this part of the cell (in width or height) is not a digit alone
# (a digit joined with a hand-drawn line): then only its part in the inner square is used.
DIGIT_MAX_PART = 1.0


def cell_box(cell):
    """(x0, y0, x1, y1) of a cell from its TL, TR, BL, BR corners."""
    (tlx, tly), (trx, try_), (blx, bly), (brx, bry) = cell
    return min(tlx, blx), min(tly, try_), max(trx, brx), max(bly, bry)


def cell_digit(bin_img, cell):
    """
    The digit of a cell, or None for an empty cell.
      1. the largest component of the inner square (area >= 300, filter_inner_components)
         is the seed;
      2. the digit is the whole connected component containing the seed, found in the
         cell grown by DIGIT_AREA_GROW (so parts outside the inner square are kept);
      3. if that component is larger than the cell (digit touching a line), the part
         in the inner square is used, as before.
    Returns (digit_img, bbox): digit_img = 0/255 image of the digit alone (other ink
    removed), bbox = (x, y, w, h) of the digit in bin_img coordinates.
    """
    TL, TR, BL, BR = cell
    cell_inner, (xq0, yq0, _, _) = crop_inner_square(bin_img, TL, TR, BL, BR)
    kept, _, inner_labels = filter_inner_components(cell_inner)
    if not kept:
        return None
    seed = max(kept, key=lambda c: c["area"])

    # One pixel of the seed, in image coordinates.
    sy, sx = np.argwhere(inner_labels == seed["label"])[0]
    sx, sy = int(sx) + xq0, int(sy) + yq0

    # The grown cell area.
    x0, y0, x1, y1 = cell_box(cell)
    cw, ch = x1 - x0, y1 - y0
    H, W = bin_img.shape[:2]
    ax0 = max(0, int(x0 - DIGIT_AREA_GROW * cw))
    ay0 = max(0, int(y0 - DIGIT_AREA_GROW * ch))
    ax1 = min(W, int(x1 + DIGIT_AREA_GROW * cw))
    ay1 = min(H, int(y1 + DIGIT_AREA_GROW * ch))
    area = bin_img[ay0:ay1, ax0:ax1]

    _, labels, stats, _ = cv2.connectedComponentsWithStats(area)
    label = labels[sy - ay0, sx - ax0]
    x, y, w, h, _ = stats[label]

    if label == 0 or w > DIGIT_MAX_PART * cw or h > DIGIT_MAX_PART * ch:
        # Fallback: the seed inside the inner square only.
        x, y, w, h = seed["bbox"]
        digit = np.where(inner_labels[y:y + h, x:x + w] == seed["label"], 255, 0).astype(np.uint8)
        return digit, (x + xq0, y + yq0, w, h)

    digit = np.where(labels[y:y + h, x:x + w] == label, 255, 0).astype(np.uint8)
    return digit, (x + ax0, y + ay0, w, h)


def detect_board_from_cells(rotated_bin_img_cleaned, cells, height, width):
    digits_flat = []

    for cell in cells:
        found = cell_digit(rotated_bin_img_cleaned, cell)
        if found is None:
            digits_flat.append(None)
            continue
        digit_img, (_, _, w, h) = found
        digits_flat.append(classify_digit(digit_img, (0, 0, w, h)))

    # reshape flat list into [height][width]
    board = []
    idx = 0
    for r in range(height):
        row = []
        for c in range(width):
            row.append(digits_flat[idx])
            idx += 1
        board.append(row)

    return board


def debug_board_digits(rotated_bin, cells, out_path):
    """
    Black image with the cells (green) and the whole digits as they go to classify_digit
    (replaces debug_clean_grid, which pasted only the part inside the inner square).
    """
    dbg = create_clean_grid_debug(rotated_bin)
    draw_cells_on_debug(dbg, cells)
    for cell in cells:
        found = cell_digit(rotated_bin, cell)
        if found is None:
            continue
        digit_img, (x, y, w, h) = found
        region = dbg[y:y + h, x:x + w]
        region[digit_img > 0] = (255, 255, 255)
    cv2.imwrite(out_path, dbg)
