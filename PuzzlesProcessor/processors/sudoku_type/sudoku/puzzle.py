from processors.common.puzzle_type import PuzzleType
from processors.sudoku_type.sudoku.pipeline import process_sudokus_logimix

PUZZLE = PuzzleType(
    name="sudoku",
    data_dir="data/sudoku_type/sudoku",
    handlers={
        "logiMix": lambda path: process_sudokus_logimix(path, True),  # True = debug
    },
)
