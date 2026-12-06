import os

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

def build_output_path(input_path):
    """
        Builds an output directory structure mirroring the input path after 'data/'.

        Examples:
            data/nonogram/logi/2025/07/12.png
        becomes:
            output/nonogram/logi/2025/07/12/

            data/nonogram/nonograms_katana/flower.png
        becomes:
            output/nonogram/nonograms_katana/flower/
    """

    # Normalize separators
    parts = input_path.replace("\\", "/").split("/")

    # Must start with "data"
    if parts[0] != "data":
        raise ValueError(f"Input path must start with 'data/': {input_path}")

    # Remove "data"
    parts = parts[1:]

    # Last element is filename
    filename = parts[-1]
    name_without_ext = os.path.splitext(filename)[0]

    # Everything except filename is folder structure
    folder_parts = parts[:-1]

    # Build output path
    output_dir = os.path.join("output", *folder_parts, name_without_ext)

    os.makedirs(output_dir, exist_ok=True)
    return output_dir

def validate_nonogram_sequences(result):
    """
        Validates OCR consistency:
        - number of rowSequences == height
        - number of columnSequences == width
        - sum of all rowSequences == sum of all columnSequences

        Returns a dict with validation status and error messages.
    """

    height = result.get("height")
    width = result.get("width")
    row_seq = result.get("rowSequences", [])
    col_seq = result.get("columnSequences", [])

    errors = []

    # 1. Check row sequence count
    if height is not None and len(row_seq) != height:
        errors.append(
            f"Row count mismatch: height={height}, rowSequences={len(row_seq)}"
        )

    # 2. Check column sequence count
    if width is not None and len(col_seq) != width:
        errors.append(
            f"Column count mismatch: width={width}, columnSequences={len(col_seq)}"
        )

    # 3. Check total black cell sum
    sum_rows = sum(sum(seq) for seq in row_seq)
    sum_cols = sum(sum(seq) for seq in col_seq)

    if sum_rows != sum_cols:
        errors.append(
            f"Black cell sum mismatch: rows={sum_rows}, columns={sum_cols}"
        )

    if errors:
        return {
            "valid": False,
            "errors": errors
        }

    return {
        "valid": True,
        "errors": []
    }
