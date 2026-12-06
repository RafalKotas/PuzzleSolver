import os

def detect_puzzle_type_from_path(path):
    """
    Detects puzzle type from a file path by matching known puzzle names
    against path components.
    """

    known_types = {
        "akari",
        "architect",
        "hitori",
        "nonogram",
        "piramids",
        "slitherlink",
        "sudoku"
    }

    parts = path.replace("\\", "/").split("/")

    for p in parts:
        if p in known_types:
            return p

    return None

def list_all_puzzle_files(puzzle_type, base_path, sources):
    """
    Returns a list of all .png files inside:
        base_path/<source>/**/**/*.png
    EXCLUDING any files inside folders named 'templates'.
    """

    all_files = []

    for src in sources:
        src_path = os.path.join(base_path, src)

        if not os.path.isdir(src_path):
            print(f"WARNING: {puzzle_type} source not found: {src_path}")
            continue

        for root, dirs, files in os.walk(src_path):

            # skip template folders
            if "templates" in root.replace("\\", "/").lower():
                continue

            for f in files:
                if f.lower().endswith(".png"):
                    full_path = os.path.join(root, f)
                    all_files.append(full_path)

    return sorted(all_files)
