"""
The board of a number crossword (logiMix): one large dark area with the white cells and the
white clue numbers inside it.

The common logiMix binarization (adaptive threshold) does not suit it: inside a large uniform
dark area the local mean is dark too, so the board turns into noise and outlines. A global
threshold (Otsu) separates the dark board from the paper cleanly: the board is the largest
dark component, with the white cells as holes - its box is the board box.
"""
import cv2
import numpy as np


def dark_mask(gray):
    """Dark pixels (board, print) = 255, paper = 0; Otsu threshold on the blurred gray image."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, mask = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return mask


def find_board(mask):
    """
    The board = the largest dark component of mask.
    Returns (box, board_mask): box = {"x_min", "x_max", "y_min", "y_max"} (x_max / y_max
    exclusive, as find_white_frame), board_mask = 255 on the board component only.
    """
    num, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if num < 2:
        return None, None
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    x, y, w, h, _ = stats[i]
    box = {"x_min": int(x), "x_max": int(x + w), "y_min": int(y), "y_max": int(y + h)}
    return box, (labels == i).astype(np.uint8) * 255
