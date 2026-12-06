from processors.akari.pazyl.pipeline import process_akari_pazyl
from processors.common.puzzle_type import PuzzleType

PUZZLE = PuzzleType(
    name="akari",
    data_dir="data/akari",
    handlers={
        "pazyl": lambda path: process_akari_pazyl(path, True),  # True = debug
    },
)
