import os
from functools import cache

from processors.common.puzzle_type import PuzzleType
from processors.slitherlink.logiMix.debug import print_validation_table_headers
from processors.slitherlink.logiMix.pipeline import process_slither_link_logi_mix
from processors.slitherlink.logiMix.validation import (
    build_validation_row,
    load_manual_filenames,
    print_validation_row,
)
from processors.slitherlink.pazyl.pipeline import process_slitherlink_pazyl

DATA_DIR = "data/slitherlink"
MANUAL_FILENAMES_CSV = os.path.join(
    DATA_DIR, "logiMix", "slitherlink_year_month_puzzleid_filenames_manual.csv"
)


@cache
def _manual_filenames():
    # Wczytywane raz, przy pierwszym pliku logiMix.
    return load_manual_filenames(MANUAL_FILENAMES_CSV)


def _process_logimix(path):
    result = process_slither_link_logi_mix(path, "slitherlink", True)  # True = debug
    # Kontrola nazwy pliku / ID / rozmiaru – wypisywana jako wiersz tabeli.
    print_validation_row(build_validation_row(path, result, _manual_filenames()))
    return result


PUZZLE = PuzzleType(
    name="slitherlink",
    data_dir=DATA_DIR,
    handlers={
        "pazyl": process_slitherlink_pazyl,
        "logiMix": _process_logimix,
    },
    on_start=print_validation_table_headers,
)
