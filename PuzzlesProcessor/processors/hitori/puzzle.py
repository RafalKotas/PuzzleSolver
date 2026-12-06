from processors.common.puzzle_type import PuzzleType
from processors.hitori.pazyl.pipeline import process_hitori_pazyl

PUZZLE = PuzzleType(
    name="hitori",
    data_dir="data/hitori",
    handlers={
        "pazyl": lambda path: process_hitori_pazyl(path, True),  # True = debug
    },
)
