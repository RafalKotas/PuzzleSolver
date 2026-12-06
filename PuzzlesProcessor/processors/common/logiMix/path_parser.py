import os

def parse_logi_mix_path(path):
    # Normalize separators
    parts = path.replace("\\", "/").split("/")

    # Example:
    # data/architect/logiMix/2026/01/15_1.png
    # parts = ["data","architect","logiMix","2026","01","13_1.png"]

    year = parts[-3]
    month = parts[-2]
    puzzle_id = os.path.splitext(parts[-1])[0]

    return year, month, puzzle_id