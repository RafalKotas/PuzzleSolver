"""
Puzzle data of a number crossword: the grid and the runs (sum constraints).

A run = a clue and the white cells it sums: from the clue cell to the right ("across", the
number in the top-right triangle) or down ("down", the number in the bottom-left triangle),
up to the first cell that is not white. For a solver every run means: the digits in its
cells are 1-9, all different, and add up to "sum". Every white cell lies in one across and
one down run.

Coordinates are [col, row] in grid units from [0, 0] at the top-left. "sum" is 0 until the
clue numbers are read.
"""
GRID_SYMBOLS = {"white": ".", "clue": "K", "black": "#"}
DIRECTIONS = {"across": (1, 0), "down": (0, 1)}


def run_cells(grid, col, row, direction):
    """White cells after the clue cell (col, row) in a direction, up to the first non-white one."""
    dc, dr = DIRECTIONS[direction]
    rows, cols = len(grid), len(grid[0])
    cells = []
    c, r = col + dc, row + dr
    while 0 <= c < cols and 0 <= r < rows and grid[r][c] == "white":
        cells.append([c, r])
        c, r = c + dc, r + dr
    return cells


def build_runs(cells):
    """
    Runs of all clue cells, ordered by row, column, across before down. A clue cell has a run
    in a direction when the cell next to it in that direction is white.
    """
    grid = cells["grid"]
    runs = []
    for r, row in enumerate(grid):
        for c, kind in enumerate(row):
            if kind != "clue":
                continue
            for direction in DIRECTIONS:
                run = run_cells(grid, c, r, direction)
                if run:
                    runs.append({"clue": [c, r], "dir": direction, "sum": 0,
                                 "length": len(run), "cells": run})
    return runs


def check_runs(runs, cells, clues):
    """
    Consistency checks (messages for debug / review; empty list = all fine):
      - a run without digits in its triangle, or digits without a run,
      - a white cell not in exactly one across and one down run.
    """
    problems = []
    has_run = {(tuple(r["clue"]), r["dir"]) for r in runs}
    for c in clues:
        for direction in DIRECTIONS:
            key = ((c["col"], c["row"]), direction)
            digits = len(c[direction])
            if key in has_run and digits == 0:
                problems.append(f"clue ({c['col']}, {c['row']}) {direction}: run without digits")
            elif key not in has_run and digits > 0:
                problems.append(f"clue ({c['col']}, {c['row']}) {direction}: {digits} digit(s) without a run")
    count = {}
    for run in runs:
        for cell in run["cells"]:
            count.setdefault((tuple(cell), run["dir"]), 0)
            count[(tuple(cell), run["dir"])] += 1
    for col, row in cells["white"]:
        for direction in DIRECTIONS:
            n = count.get(((col, row), direction), 0)
            if n != 1:
                problems.append(f"white ({col}, {row}): in {n} {direction} run(s)")
    return problems


def build_puzzle_data(filename, difficulty, cells, runs):
    """The puzzle JSON: filename, difficulty, grid size, grid rows as text, runs."""
    return {
        "filename": filename,
        "difficulty": difficulty,
        "size": {"cols": cells["cols"], "rows": cells["rows"]},
        "grid": ["".join(GRID_SYMBOLS[k] for k in row) for row in cells["grid"]],
        "runs": runs,
    }


def to_json_text(data):
    """
    JSON text with one run per line and the grid rows one per line - readable and still
    valid JSON.
    """
    import json
    lines = ["{"]
    lines.append(f'  "filename": {json.dumps(data["filename"])},')
    lines.append(f'  "difficulty": {json.dumps(data["difficulty"])},')
    lines.append(f'  "size": {json.dumps(data["size"])},')
    lines.append('  "grid": [')
    lines.append(",\n".join(f"    {json.dumps(r)}" for r in data["grid"]))
    lines.append("  ],")
    lines.append('  "runs": [')
    lines.append(",\n".join(f"    {json.dumps(r)}" for r in data["runs"]))
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"
