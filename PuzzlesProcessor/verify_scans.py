import os

# All puzzle types that may appear in logiMix
LOGIMIX_TYPES = [
    "architect",
    "einstein_type",
    "mosaic",
    "nonogram",
    "num_crossword",
    "perimeters",
    "piramids",
    "saper_snake",
    "slitherlink",
    "sudoku",
    "sudoku_chains",
    "sudoku_consecutive_num_groups",
    "sudoku_dots",
    "sudoku_double",
    "sudoku_double_groups",
    "sudoku_sums"
]

BASE_PATH = "data/"
SOURCE = "logiMix"


def list_year_month_folders():
    """
    Returns all (puzzle_type, year, month, folder_path) for:
        data/<puzzle_type>/logiMix/<year>/<month>/
    """
    results = []

    for puzzle_type in sorted(os.listdir(BASE_PATH)):
        type_path = os.path.join(BASE_PATH, puzzle_type)
        if not os.path.isdir(type_path):
            continue

        if puzzle_type not in LOGIMIX_TYPES:
            continue

        source_path = os.path.join(type_path, SOURCE)
        if not os.path.isdir(source_path):
            continue

        for year in sorted(os.listdir(source_path)):
            year_path = os.path.join(source_path, year)
            if not os.path.isdir(year_path):
                continue

            for month in sorted(os.listdir(year_path)):
                month_path = os.path.join(year_path, month)
                if not os.path.isdir(month_path):
                    continue

                results.append((puzzle_type, year, month, month_path))

    return results


def list_puzzles_in_folder(folder_path, puzzle_type):
    """
    Returns a list of (filename_without_ext, puzzle_type)
    for all .png files inside folder_path.
    """
    puzzles = []

    for root, dirs, files in os.walk(folder_path):
        for f in files:
            if f.lower().endswith(".png"):
                name = os.path.splitext(f)[0]
                puzzles.append((name, puzzle_type))

    return puzzles


def extract_numeric_prefix(name):
    """
    Extracts leading digits from a filename.
    Example:
        "3.png" → 3
        "3_1.png" → 3
        "12a.png" → 12
    """
    num = ""
    for ch in name:
        if ch.isdigit():
            num += ch
        else:
            break
    return int(num) if num else None


def verify_logimix():
    """
    For each year-month:
    - print YYYY-MM (with COMPLETE if pages 3..58 are all present)
    - print dictionary: page_number → { puzzle_type, count }
    """

    year_months = list_year_month_folders()

    # Group by year-month (because puzzle types are separate folders)
    grouped = {}

    for puzzle_type, year, month, folder_path in year_months:
        key = (year, month)
        if key not in grouped:
            grouped[key] = []
        grouped[key].append((puzzle_type, folder_path))

    # Process each year-month
    for (year, month), entries in sorted(grouped.items()):
        all_puzzles = []

        # Collect puzzles from all puzzle types for this month
        for puzzle_type, folder_path in entries:
            puzzles = list_puzzles_in_folder(folder_path, puzzle_type)
            all_puzzles.extend(puzzles)

        # Build dictionary: page_number → { puzzle_type: ..., count: ... }
        index = {}

        for name, ptype in all_puzzles:
            num = extract_numeric_prefix(name)
            if num is None:
                continue

            if num not in index:
                index[num] = {
                    "puzzle_type": ptype,
                    "count": 0
                }

            index[num]["count"] += 1

        # Determine if COMPLETE (pages 3..58)
        expected_pages = set(range(3, 59))  # 3..58 inclusive
        found_pages = set(index.keys())

        is_complete = (found_pages == expected_pages)

        # Print header
        print("\n==============================")
        if is_complete:
            print(f"   {year}-{month} COMPLETE")
        else:
            print(f"   {year}-{month}")
        print("==============================")

        if not index:
            print("No puzzles found.")
            continue

        # Print dictionary
        print("\nPuzzle index:")
        for num in sorted(index.keys()):
            entry = index[num]
            print(f"{num}: {{ puzzle_type: {entry['puzzle_type']}, count: {entry['count']} }}")

        # If incomplete, show missing pages
        missing = sorted(expected_pages - found_pages)
        if missing:
            print("\nMissing pages:", missing)



if __name__ == "__main__":
    verify_logimix()
