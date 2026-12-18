"""
Filename of a number crossword (logiMix), e.g. "k03700": six characters below the board,
at its right side.
"""
from processors.common.logiMix.ocr_filename import find_filename_group, sort_filename_digits

FILENAME_MIN_H = 20       # px: the characters are ~41-43 px high
FILENAME_MAX_H = 80
FILENAME_MAX_DIST = 50    # px between the centres of neighbouring characters
FILENAME_COUNT = 6        # "k" + 5 digits


def filename_candidates(components, board):
    """Components below the board with the height of a filename character."""
    return [c for c in components
            if c["bbox"][1] >= board["y_max"] - 5
            and FILENAME_MIN_H <= c["bbox"][3] <= FILENAME_MAX_H]


def find_filename(components, board):
    """
    The filename characters, sorted left -> right (the 1st one is the letter "k"),
    or [] when nothing was found.
    """
    candidates = filename_candidates(components, board)
    if not candidates:
        return []
    group = find_filename_group(candidates, max_dist=FILENAME_MAX_DIST, expected_count=FILENAME_COUNT)
    return sort_filename_digits(group)
