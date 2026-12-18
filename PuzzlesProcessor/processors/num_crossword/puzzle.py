from processors.common.puzzle_type import PuzzleType
from processors.num_crossword.logiMix.pipeline import process_num_crossword_logimix

PUZZLE = PuzzleType(
    name="num_crossword",
    data_dir="data/num_crossword",
    handlers={
        "logiMix": lambda path: process_num_crossword_logimix(path, False),  # True = debug images
    },
)
