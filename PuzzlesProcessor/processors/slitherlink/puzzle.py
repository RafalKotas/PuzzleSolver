from processors.common.puzzle_type import PuzzleType
from processors.slitherlink.logiMix.pipeline import process_slither_link_logi_mix
from processors.slitherlink.pazyl.pipeline import process_slitherlink_pazyl

DATA_DIR = "data/slitherlink"


def _process_logimix(path):
    # The accuracy is checked with tools/slitherlink (collect_features / compare_features)
    # against logs_and_notes/slitherlink_manual_features.csv, not here.
    return process_slither_link_logi_mix(path, debug=False)


PUZZLE = PuzzleType(
    name="slitherlink",
    data_dir=DATA_DIR,
    handlers={
        "pazyl": process_slitherlink_pazyl,
        "logiMix": _process_logimix,
    },
)
