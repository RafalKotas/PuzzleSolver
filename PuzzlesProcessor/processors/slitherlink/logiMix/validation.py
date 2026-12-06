VALID_IDS = {
    "3": (11, 11),
    "10_1": (10, 15),
    "10_2": (10, 15),
    "15_1": (10, 15),
    "15_2": (10, 15),
    "24_1": (10, 15),
    "24_2": (10, 15),
    "29_1": (10, 15),
    "29_2": (10, 15),
    "38_1": (10, 15),
    "38_2": (10, 15),
    "43_1": (10, 15),
    "43_2": (10, 15),
    "51": (23, 17),
}

VALID_IDS_EDITED = {
    "3_edited": (11, 11),
    "10_1_edited": (10, 15),
    "10_2_edited": (10, 15),
    "15_1_edited": (10, 15),
    "15_2_edited": (10, 15),
    "24_1_edited": (10, 15),
    "24_2_edited": (10, 15),
    "29_1_edited": (10, 15),
    "29_2_edited": (10, 15),
    "38_1_edited": (10, 15),
    "38_2_edited": (10, 15),
    "43_1_edited": (10, 15),
    "43_2_edited": (10, 15),
    "51_edited": (23, 17),
}

def load_manual_filenames(csv_path):
    """
    Load manual filename mapping from a space-separated file:
    Each line:
        year month puzzle_id [correct_filename]
    If correct_filename is missing, we store None.
    """

    mapping = {}

    with open(csv_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            # skip header line if present
            if line.startswith("year ") or line.startswith("year\t"):
                continue

            parts = line.split()

            # expected: year month puzzle_id [correct_filename]
            if len(parts) < 3:
                # malformed line → skip
                continue

            year = parts[0]
            month = parts[1]
            puzzle_id = parts[2]

            if len(parts) >= 4:
                correct_filename = parts[3]
            else:
                correct_filename = None

            key = (year, month, puzzle_id)
            mapping[key] = correct_filename

    return mapping

def get_manual_filename(year, month, puzzle_id, mapping):
    """
    Return correct filename for given (year, month, puzzle_id).
    If not found, return None.
    """

    key = (str(year), str(month), str(puzzle_id))
    return mapping.get(key, None)

def validate_filename(filename):
    if not filename or len(filename) != 6 or not filename.startswith("w"):
        return False, None

    num_str = filename[1:]
    if not num_str.isdigit():
        return False, None

    num = int(num_str)
    in_range = 5370 <= num <= 6263

    return True, in_range

def validate_puzzle_id(puzzle_id):
    for valid in VALID_IDS.keys():
        if puzzle_id == valid or puzzle_id.startswith(valid + "_"):
            return True, valid
    return False, None

def validate_size(puzzle_id_key, height, width):
    if puzzle_id_key not in VALID_IDS:
        return False, None, None

    exp_h, exp_w = VALID_IDS[puzzle_id_key]
    ok = (height == exp_h and width == exp_w)

    return ok, exp_h, exp_w

def build_validation_row(path, result, manual_mapping):
    manual_filename = get_manual_filename(result["year"], result["month"], result["puzzle_id"], manual_mapping)

    puzzle_id = result["puzzle_id"]
    puzzle_id_ok, puzzle_id_key = validate_puzzle_id(puzzle_id)

    height = result["height"]
    width = result["width"]

    size_ok, exp_h, exp_w = validate_size(puzzle_id_key, height, width)

    filename = result["filename"]
    filename_len_ok, filename_range_ok = validate_filename(filename)

    filenames_consistency = (manual_filename is not None and manual_filename == filename)

    return {
        "path": path,
        "puzzle_id": puzzle_id,
        "puzzle_id_ok": puzzle_id_ok,

        "height": height,
        "expected_height": exp_h,
        "width": width,
        "expected_width": exp_w,
        "size_ok": size_ok,

        "filename": filename,
        "filename_len_ok": filename_len_ok,
        "filename_range_ok": filename_range_ok,
        "filenames_consistency": filenames_consistency
    }

def print_validation_row(row):
    print(
        str(row["path"].ljust(60)) + "\t" +
        str(row["puzzle_id"]).ljust(15) + "\t" +
        str(row["puzzle_id_ok"]).ljust(12) + "\t" +
        str(row["height"]).ljust(6) + "\t" +
        str(row["expected_height"]).ljust(5) + "\t" +
        str(row["width"]).ljust(5) + "\t" +
        str(row["expected_width"]).ljust(5) + "\t" +
        str(row["size_ok"]).ljust(8) + "\t" +
        str(row["filename"]).ljust(10) + "\t" +
        str(row["filename_len_ok"]).ljust(17) + "\t" +
        str(row["filename_range_ok"]).ljust(18) + "\t" +
        str(row["filenames_consistency"]).ljust(21)
    )
