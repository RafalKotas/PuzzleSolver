from processors.architect.logiMix.pipeline import process_architect_logi_mix
from processors.common.puzzle_type import PuzzleType

PUZZLE = PuzzleType(
    name="architect",
    data_dir="data/architect",
    handlers={
        "logiMix": lambda path: process_architect_logi_mix(path, True),  # True = debug
    },
)
