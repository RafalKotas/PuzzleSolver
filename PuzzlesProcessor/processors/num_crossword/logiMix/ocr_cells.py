"""
Cells of a number crossword (logiMix), found on the binary board image (board_binary: the board
box, light = 255; coordinates relative to the board's top-left corner).

  1. white cells: big, square light components (one cell each); cells merged where the grid
     line between them broke are not used here,
  2. grid lines: pitch = median distance between neighbouring white cells, offset = where the
     cells sit modulo the pitch; the lines then run with that pitch over the whole board,
  3. each grid element (the area between two neighbouring lines in x and in y, shrunk by
     CELL_MARGIN so the grid lines and the neighbours' edges drop out) is classified:
       white - over WHITE_EDGE_SHARE of its edge strip is light: the strip EDGE_WIDTH * pitch wide
               along the four sides of the shrunk element (a handwritten digit, a crossing-out
               or a blot sits in the middle of a white cell and only touches the edge),
       clue  - at least CLUE_MIN_PARTS separate light parts (the diagonal + digit(s)),
       black - the rest (background),
  4. coordinates in grid units: (col, row) from (0, 0) at the top-left.
"""
import cv2
import numpy as np

CELL_MIN_SIDE = 1 / 30      # a white cell: both sides >= this part of the board width
CELL_MAX_ASPECT = 1.25      # ... and roughly square (merged cells are longer)
PITCH_MAX_STEP = 1.6        # neighbours: centre distance up to this many cell sides
CELL_MARGIN = 0.08          # part of the pitch cut off on each side of a grid element
EDGE_WIDTH = 0.12           # width of the edge strip, part of the pitch (pitch 214 px: 26 px;
                            # the shrunk element is 0.84 pitch wide, its middle 0.60 pitch is not used)
WHITE_EDGE_SHARE = 0.5      # a white cell: light share of the edge strip (2022/06/4 white cells
                            # with handwritten digits 90-100 %, a cell with a blot in 2022/06/54 78 %;
                            # clue cells 3.5-17 %: dark, light only where the diagonal enters two
                            # corners and where a clue digit is near the edge; background 0 %)
CLUE_MIN_PARTS = 2          # a clue cell: at least this many light parts
PART_MIN_AREA = 0.002       # a light part: at least this part of pitch^2 (drops specks)
EDGE_MIN_SHARE = 0.5        # a grid element at the board edge must lie in the board by this part


def white_cell_boxes(board_bin):
    """Single white cells: light components, big and square. Returns (x, y, w, h) boxes."""
    num, _, stats, _ = cv2.connectedComponentsWithStats(board_bin)
    min_side = CELL_MIN_SIDE * board_bin.shape[1]
    boxes = []
    for i in range(1, num):
        x, y, w, h, _ = (int(v) for v in stats[i])
        if min(w, h) >= min_side and max(w, h) <= CELL_MAX_ASPECT * min(w, h):
            boxes.append((x, y, w, h))
    return boxes


def grid_pitch(boxes, axis):
    """
    Pitch along an axis (0 = x, 1 = y): median centre distance between cells that are
    neighbours along that axis (same row / column, next one).
    """
    side = float(np.median([b[2 + axis] for b in boxes]))
    centres = [(b[0] + b[2] / 2, b[1] + b[3] / 2) for b in boxes]
    steps = []
    for i, a in enumerate(centres):
        for j, b in enumerate(centres):
            if i == j:
                continue
            along, across = b[axis] - a[axis], abs(b[1 - axis] - a[1 - axis])
            if across < side / 2 and side <= along <= PITCH_MAX_STEP * side:
                steps.append(along)
    return float(np.median(steps)) if steps else None


def grid_offset(boxes, axis, pitch):
    """
    Position of the grid line before a cell, modulo the pitch: the middle between the cell and
    its neighbour = cell start - (pitch - side) / 2. Circular mean, so values near 0 and near
    the pitch do not cancel out.
    """
    starts = [b[axis] - (pitch - b[2 + axis]) / 2 for b in boxes]
    angles = [2 * np.pi * (s % pitch) / pitch for s in starts]
    mean = np.arctan2(np.mean(np.sin(angles)), np.mean(np.cos(angles)))
    return (mean % (2 * np.pi)) * pitch / (2 * np.pi)


def grid_lines(offset, pitch, size):
    """
    Lines offset + k * pitch covering the board [0, size): the first / last element is kept
    when at least EDGE_MIN_SHARE of it lies on the board.
    """
    first = offset - pitch * np.floor(offset / pitch)          # first line >= 0
    if first > (1 - EDGE_MIN_SHARE) * pitch:
        first -= pitch                                          # element before it is on the board
    lines = [first]
    while lines[-1] + pitch <= size + (1 - EDGE_MIN_SHARE) * pitch:
        lines.append(lines[-1] + pitch)
    return [int(round(v)) for v in lines]


def edge_share(crop, width):
    """Light share of the strip `width` px wide along the four sides of crop."""
    h, w = crop.shape
    width = max(1, min(width, h // 2, w // 2))
    strip = np.ones((h, w), bool)
    strip[width:h - width, width:w - width] = False
    return float(np.count_nonzero(crop[strip])) / max(1, int(strip.sum()))


def classify_cell(board_bin, x0, y0, x1, y1, pitch):
    """
    Returns ("white" | "clue" | "black", white_share, edge_share, parts) for the grid element
    [x0, x1) x [y0, y1), shrunk by CELL_MARGIN * pitch on each side; white_share = light share
    of the whole shrunk element (for debug), edge_share = of its edge strip (decides "white").
    """
    m = int(round(CELL_MARGIN * pitch))
    h, w = board_bin.shape
    xa, ya, xb, yb = max(0, x0 + m), max(0, y0 + m), min(w, x1 - m), min(h, y1 - m)
    crop = board_bin[ya:yb, xa:xb]
    if crop.size == 0:
        return "black", 0.0, 0.0, 0
    share = float(np.count_nonzero(crop)) / crop.size
    edge = edge_share(crop, int(round(EDGE_WIDTH * pitch)))
    if edge > WHITE_EDGE_SHARE:
        return "white", share, edge, 1
    num, _, stats, _ = cv2.connectedComponentsWithStats(crop)
    parts = int(np.count_nonzero(stats[1:, cv2.CC_STAT_AREA] >= PART_MIN_AREA * pitch * pitch))
    return ("clue" if parts >= CLUE_MIN_PARTS else "black"), share, edge, parts


def find_cells(board_bin):
    """
    Returns a dict, or None when no white cells were found:
      x_lines, y_lines  - grid line positions on board_bin,
      cols, rows        - number of grid elements (coordinates 0..cols-1, 0..rows-1),
      white, clues      - lists of (col, row),
      grid              - rows x cols list of "white" / "clue" / "black",
      cells             - per element: dict col, row, kind, box (x0, y0, x1, y1), share,
                          edge_share, parts,
      white_boxes       - the single white cells the grid was fitted to.
    """
    boxes = white_cell_boxes(board_bin)
    if len(boxes) < 2:
        return None
    px, py = grid_pitch(boxes, 0), grid_pitch(boxes, 1)
    if px is None and py is None:
        return None
    px, py = px or py, py or px
    h, w = board_bin.shape
    x_lines = grid_lines(grid_offset(boxes, 0, px), px, w)
    y_lines = grid_lines(grid_offset(boxes, 1, py), py, h)

    cells, white, clues, grid = [], [], [], []
    for r in range(len(y_lines) - 1):
        row = []
        for c in range(len(x_lines) - 1):
            box = (x_lines[c], y_lines[r], x_lines[c + 1], y_lines[r + 1])
            kind, share, edge, parts = classify_cell(board_bin, *box, min(px, py))
            cells.append({"col": c, "row": r, "kind": kind, "box": box, "share": share,
                          "edge_share": edge, "parts": parts})
            row.append(kind)
            if kind == "white":
                white.append((c, r))
            elif kind == "clue":
                clues.append((c, r))
        grid.append(row)
    return {
        "x_lines": x_lines,
        "y_lines": y_lines,
        "cols": len(x_lines) - 1,
        "rows": len(y_lines) - 1,
        "pitch": (px, py),
        "white": white,
        "clues": clues,
        "grid": grid,
        "cells": cells,
        "white_boxes": boxes,
    }


def grid_to_text(cells):
    """The grid as text: '.' white, 'K' clue, '#' black; one line per row."""
    symbols = {"white": ".", "clue": "K", "black": "#"}
    return "\n".join("".join(symbols[k] for k in row) for row in cells["grid"])