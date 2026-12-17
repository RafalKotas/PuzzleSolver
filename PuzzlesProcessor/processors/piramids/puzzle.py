from processors.common.puzzle_type import PuzzleType
from processors.piramids.logiMix.pipeline import process_piramids_logimix

PUZZLE = PuzzleType(
    name="piramids",
    data_dir="data/piramids",
    handlers={
        "logiMix": lambda path: process_piramids_logimix(path, False),  # True = debug images
    },
)
