"""
Digits of the clue numbers (logiMix number crossword), found on the binary board image.

A clue cell is split by its diagonal (top-left -> bottom-right) into two triangles; a number
sits in each of them, near the corner opposite the diagonal:
  across - top-right quarter of the cell: the sum of the white cells to the right,
  down   - bottom-left quarter of the cell: the sum of the white cells below.
In each quarter the light components are the digits. Components touching the quarter's border
are dropped: there the diagonal passes through the quarter's corner, and the grid line or the
edge of a neighbouring white cell may reach into it.

The digits are white on black, as in the filename binary, so the filename OCR
(classify_digit_by_stats) reads them; the digits of one quarter, left -> right, make the number.
"""
import cv2

from processors.common.ocr_digits_common import classify_digit_by_stats

DIGIT_MIN_AREA = 0.002     # a digit: at least this part of the cell area (drops specks)
DIGIT_MIN_HEIGHT = 0.15    # ... and at least this part of the cell height


def quarters(box):
    """(across, down) quarter boxes (x0, y0, x1, y1) of a cell box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2
    return (mx, y0, x1, my), (x0, my, mx, y1)


def touches_border(x, y, w, h, width, height):
    return x == 0 or y == 0 or x + w >= width or y + h >= height


def digits_in_quarter(board_bin, quarter, cell_w, cell_h):
    """
    Digit boxes (x, y, w, h) in board_bin coordinates inside the quarter, sorted left -> right.
    Returns (digits, rejected): rejected = components touching the border (for debug).
    """
    x0, y0, x1, y1 = (max(0, v) for v in quarter)
    crop = board_bin[y0:y1, x0:x1]
    if crop.size == 0:
        return [], []
    num, _, stats, _ = cv2.connectedComponentsWithStats(crop)
    height, width = crop.shape
    digits, rejected = [], []
    for i in range(1, num):
        x, y, w, h, area = (int(v) for v in stats[i])
        if area < DIGIT_MIN_AREA * cell_w * cell_h:
            continue
        box = (x0 + x, y0 + y, w, h)
        if touches_border(x, y, w, h, width, height):
            rejected.append(box)
        elif h >= DIGIT_MIN_HEIGHT * cell_h:
            digits.append(box)
    digits.sort(key=lambda b: b[0])
    return digits, rejected


def find_clue_digits(board_bin, cells):
    """
    For every clue cell of find_cells: a dict col, row, box, the two quarters and their digit
    boxes - "across" (top-right, row sum) and "down" (bottom-left, column sum). A list
    without digits means no number in that triangle.
    """
    clues = []
    for c in cells["cells"]:
        if c["kind"] != "clue":
            continue
        x0, y0, x1, y1 = c["box"]
        across_q, down_q = quarters(c["box"])
        across, across_rej = digits_in_quarter(board_bin, across_q, x1 - x0, y1 - y0)
        down, down_rej = digits_in_quarter(board_bin, down_q, x1 - x0, y1 - y0)
        clues.append({
            "col": c["col"],
            "row": c["row"],
            "box": c["box"],
            "across_quarter": across_q,
            "down_quarter": down_q,
            "across": across,
            "down": down,
            "rejected": across_rej + down_rej,
        })
    return clues


def read_number(board_bin, boxes):
    """The number made of the digits in boxes (left -> right), or None without digits."""
    if not boxes:
        return None
    digits = ""
    for x, y, w, h in boxes:
        digits += str(classify_digit_by_stats(board_bin[y:y + h, x:x + w],
                                              two_rule="diagonal", four_rule="columns_not_8"))
    return int(digits)


def read_clue_numbers(board_bin, clues):
    """Adds "across_value" and "down_value" (int or None) to every clue of find_clue_digits."""
    for c in clues:
        c["across_value"] = read_number(board_bin, c["across"])
        c["down_value"] = read_number(board_bin, c["down"])
    return clues
