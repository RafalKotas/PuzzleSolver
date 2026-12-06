from processors.common.puzzle_type import PuzzleType
from processors.nonogram.logi.pipeline import process_single_logi_nonogram
from processors.nonogram.pazyl.pipeline import process_single_nonogram_pazyl


def _process_logi(path):
    # Ten sam procesor obsługuje oba źródła: "logi" i "logiMix".
    # Wynik zawiera result["validation"]["valid"] -> runner oznaczy plik jako OK / WRONG.
    return process_single_logi_nonogram(path, debug=False)


PUZZLE = PuzzleType(
    name="nonogram",
    data_dir="data/nonogram",
    handlers={
        "logi": _process_logi,
        "logiMix": _process_logi,
        "pazyl": lambda path: process_single_nonogram_pazyl(path, debug=False),
    },
)
