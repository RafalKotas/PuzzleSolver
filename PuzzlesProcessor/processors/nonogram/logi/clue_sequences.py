"""
Reading clue sequences from a clue area – shared by columns and rows.

Trick: the row area is transposed, so its horizontal grid lines become vertical
and the whole algorithm is written once – always for vertical lines.
Debug images are transposed back, so they look like the original area.

Steps:
  1. Grid line pixels – X positions with a long continuous vertical run of white
     (white = ink after binarization). Digits are too short to pass this test.
  2. Lines – neighbouring pixels are grouped into lines (a printed line is a few
     pixels thick). Lines are expected at a regular spacing; where a gap is too
     large, the missing lines are reconstructed (faint or broken lines on scans).
  3. Cells – each pair of neighbouring lines bounds one cell
     (one column or one row of clues).
  4. Numbers – in each cell: trim noise at the edges, find digit-sized components,
     group digits into numbers (e.g. '1' + '2' -> 12), recognize each digit.
"""

import os
from dataclasses import dataclass

import cv2
import numpy as np

from processors.nonogram.logi.ocr_common import (
    compute_base_spacing,
    compute_group_medians,
    group_raw_line_pixels,
    reconstruct_medians_with_missing_lines,
    reconstruct_missing_groups,
    trim_edges,
)

from processors.nonogram.logi.digit_classifier import classify_number
from processors.nonogram.logi.ocr_digits import (
    crop_digits,
    detect_digit_components,
    group_digits_into_numbers,
)


@dataclass(frozen=True)
class ClueAxis:
    """Settings that differ between column clues and row clues."""
    name: str                 # folder in OCR/: "columns" / "rows"
    cell_file: str            # file name of a cropped cell: "column.png" / "row.png"
    lines_prefix: str         # prefix of debug images: "vertical_lines" / "horizontal_lines"
    transpose: bool           # True for rows: horizontal lines -> vertical
    group_tolerance: int      # tolerance used in reconstruct_missing_groups
    include_lines: bool       # whether a cropped cell includes the grid lines at its edges
    digits_axis: str          # axis along which numbers follow each other: "y" (columns) / "x" (rows)
    digits_tolerance: int     # max distance between centers of digits of one number


# Column clues: numbers are stacked top -> bottom,
# digits of one number lie side by side (similar Y of their centers).
COLUMNS = ClueAxis(
    name="columns",
    cell_file="column.png",
    lines_prefix="vertical_lines",
    transpose=False,
    group_tolerance=3,
    include_lines=False,
    digits_axis="y",
    digits_tolerance=5,
)

# Row clues: numbers follow each other left -> right,
# digits of one number are close to each other (similar X of their centers).
ROWS = ClueAxis(
    name="rows",
    cell_file="row.png",
    lines_prefix="horizontal_lines",
    transpose=True,
    group_tolerance=7,
    include_lines=True,       # NOTE: kept from the original code – column cells exclude the lines
    digits_axis="x",
    digits_tolerance=40,
)

GROUP_COLORS = [
    (0, 255, 255), (0, 255, 0), (255, 0, 0), (255, 255, 0),
    (255, 0, 255), (0, 128, 255), (128, 0, 255), (255, 128, 0),
]


# --------------------------------------------------------------------------- #
# Main function
# --------------------------------------------------------------------------- #

def read_clue_sequences(area_img, axis: ClueAxis, images, debug=False):
    """
        area_img – binarized clue area (columns or rows)
        axis     – COLUMNS or ROWS
        images   – DebugImages

        Returns a list of sequences, e.g. [[1, 3], [2], [5, 1, 1], ...] – one per column/row.
    """
    # From here on, grid lines are always vertical.
    img = np.ascontiguousarray(area_img.T) if axis.transpose else area_img
    axis_dir = os.path.join("OCR", axis.name)

    # Steps 1–2: grid lines (including reconstructed ones)
    groups, missing = find_grid_lines(img, axis, debug)
    if images.enabled:
        save_lines_debug_images(img, groups, missing, axis, images, axis_dir)

    # Step 3: cells between neighbouring lines
    bounds = compute_cell_bounds(groups, axis.include_lines)
    if debug:
        print(f"[DEBUG] {axis.name} bounds:", bounds)

    # Step 4: numbers in each cell
    sequences = []
    for i, (left, right) in enumerate(bounds):
        cell_img = _to_original_orientation(img[:, left:right + 1], axis)
        numbers = read_cell_numbers(cell_img, axis, images, os.path.join(axis_dir, str(i)))
        if debug:
            print(f"[DEBUG] {axis.name} {i}: {numbers}")
        sequences.append(numbers)

    return sequences


# --------------------------------------------------------------------------- #
# Steps
# --------------------------------------------------------------------------- #

def find_grid_lines(img, axis: ClueAxis, debug=False):
    """
        Steps 1–2. Finds the vertical grid lines.

        Returns:
        - groups  – list of lines, each line = list of its X pixels (including reconstructed lines)
        - missing – X positions of the lines that were reconstructed
    """
    # 1. X positions that belong to some grid line
    raw_xs = detect_vertical_lines_raw(img, min_run=60)

    # 2. Neighbouring X positions -> one line; the median is the line's position
    groups = group_raw_line_pixels(raw_xs)
    medians = compute_group_medians(groups)

    # Typical distance between lines; larger gaps mean missing lines
    base_spacing, diffs = compute_base_spacing(medians)

    _, missing = reconstruct_medians_with_missing_lines(img, medians, base_spacing, tolerance=3)
    groups_full = reconstruct_missing_groups(
        img, groups, missing, tolerance=axis.group_tolerance, min_pixels=20
    )

    if debug:
        print(f"\n[DEBUG] {axis.name} line medians:", medians)
        print(f"[DEBUG] {axis.name} spacing: base={base_spacing}, diffs={diffs}")
        print(f"[DEBUG] {axis.name} missing lines:", missing)

    return groups_full, missing


def detect_vertical_lines_raw(img, min_run=60):
    """X positions of columns that contain a continuous vertical run of white of length >= min_run."""
    white = img == 255
    run = np.zeros(img.shape[1], dtype=np.int32)    # current run length in each column
    best = np.zeros(img.shape[1], dtype=np.int32)   # longest run so far in each column
    for row in white:                     # loop over rows, vectorized over columns
        run = (run + 1) * row             # extend the run on white, reset to 0 on black
        np.maximum(best, run, out=best)
    return np.nonzero(best >= min_run)[0].tolist()


def compute_cell_bounds(groups, include_lines):
    """
        Step 3. (left, right) bounds of each cell between neighbouring lines.
        include_lines=False: only the inside between the lines,
        include_lines=True:  from the start of the left line to the end of the right line.
    """
    bounds = []
    for g1, g2 in zip(groups[:-1], groups[1:]):
        if include_lines:
            bounds.append((min(g1), max(g2)))
        else:
            left, right = max(g1) + 1, min(g2) - 1
            if right >= left:
                bounds.append((left, right))
    return bounds


def read_cell_numbers(cell_img, axis: ClueAxis, images, cell_dir):
    """
        Step 4. Reads the numbers from one cell (one column or one row of clues).
        Returns e.g. [2, 11, 3].
    """
    # Remove sparse noise at the edges (bits of grid lines, dots)
    cell_img = trim_edges(cell_img)

    # Digit-sized components -> grouped into numbers -> cropped digit images
    components = detect_digit_components(cell_img)
    numbers = group_digits_into_numbers(components, axis.digits_axis, axis.digits_tolerance)
    digits = crop_digits(cell_img, numbers)

    images.save(os.path.join(cell_dir, axis.cell_file), cell_img)
    for n, number_digits in enumerate(digits):
        for d, digit_img in enumerate(number_digits):
            images.save(os.path.join(cell_dir, "digits", f"number_{n}", f"digit_{d}.png"), digit_img)

    # Each digit is recognized separately, then combined: [1, 2] -> 12
    numbers = [classify_number(number_digits) for number_digits in digits]

    # A number made only of fragments (pieces of cut digits, bits of grid lines)
    # comes back as None – it is not a real number, so it is dropped
    return [n for n in numbers if n is not None]


# --------------------------------------------------------------------------- #
# Debug
# --------------------------------------------------------------------------- #

def save_lines_debug_images(img, groups, missing, axis: ClueAxis, images, axis_dir):
    """
        Saves two debug images:
        - *_grouped.png       – each detected line in a different color,
        - *_missing_debug.png – the same + reconstructed lines in red.
    """
    h = img.shape[0]

    grouped = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    for i, group in enumerate(groups):
        for x in group:
            cv2.line(grouped, (x, 0), (x, h - 1), GROUP_COLORS[i % len(GROUP_COLORS)], 1)

    missing_vis = grouped.copy()
    for x in missing:
        cv2.line(missing_vis, (x, 0), (x, h - 1), (0, 0, 255), 2)

    images.save(os.path.join(axis_dir, f"{axis.lines_prefix}_grouped.png"),
                _to_original_orientation(grouped, axis))
    images.save(os.path.join(axis_dir, f"{axis.lines_prefix}_missing_debug.png"),
                _to_original_orientation(missing_vis, axis))


def _to_original_orientation(img, axis: ClueAxis):
    """Transposes the image back for rows (no-op for columns)."""
    if not axis.transpose:
        return img
    return np.ascontiguousarray(img.swapaxes(0, 1))
