import os

def save_puzzle_json(result, puzzle_name):
    """
    Writes full JSON puzzle in pretty format.
    puzzle_name: e.g. "piramids", "hitori", "architect"
    """

    # base filename (OCR ID)
    filename = result.get("filename") or result.get("base")

    # output folder
    ocr_json_dir = f"{puzzle_name}_ocr_generated"
    os.makedirs(ocr_json_dir, exist_ok=True)

    json_filename = f"{filename}.json"
    json_path = os.path.join(ocr_json_dir, json_filename)

    # build JSON string
    json_string = generate_json_string(result, puzzle_name)

    # save
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(json_string)

    return json_path

def generate_json_string(result, puzzle_name):

    def replace_none_with_zero(lst):
        return [0 if v is None else v for v in lst]

    def safe_board_value(v):
        return "-" if v is None or v == -1 else str(v)

    def safe_slither_value(v):
        return -1 if v is None or v == -1 else int(v)

    def append_string_board(out, board, safe_board_value):
        out.append('    "board": [\n')

        for r_idx, row in enumerate(board):
            line = "        [ "
            line += f'"{safe_board_value(row[0])}"'
            for v in row[1:]:
                line += f', "{safe_board_value(v)}"'
            line += " ]"
            if r_idx != len(board) - 1:
                line += ","
            out.append(line + "\n")

        out.append("    ]\n")

    def append_numeric_board(out, board, safe_slither_value):
        out.append('    "board": [\n')

        for r_idx, row in enumerate(board):
            line = "        [ "
            line += str(safe_slither_value(row[0]))
            for v in row[1:]:
                line += f', {safe_slither_value(v)}'
            line += " ]"
            if r_idx != len(board) - 1:
                line += ","
            out.append(line + "\n")

        out.append("    ]\n")

    filename = result.get("filename") or result.get("base")
    source = result.get("source", "unknown")
    year = result.get("year", "N/D")
    month = result.get("month", "N/D")
    puzzle_id = result.get("puzzle_id", "N/D")
    difficulty = result.get("difficulty", None)

    height = result.get("height")
    width = result.get("width")

    out = []
    out.append("{\n")
    out.append(f'    "filename": "{filename}",\n')
    out.append(f'    "source": "{source}",\n')
    out.append(f'    "year": "{year}",\n')
    out.append(f'    "month": "{month}",\n')
    out.append(f'    "puzzle_id": "{puzzle_id}",\n')
    out.append(f'    "difficulty": {difficulty},\n')
    out.append(f'    "height": {height},\n')
    out.append(f'    "width": {width},\n')

    # ---------------------- PUZZLE SPECIFIC ----------------------
    if puzzle_name == "piramids":
        digit_top_values = replace_none_with_zero(result["digitTopValues"])
        digit_bottom_values = replace_none_with_zero(result["digitBottomValues"])
        digit_left_values = replace_none_with_zero(result["digitLeftValues"])
        digit_right_values = replace_none_with_zero(result["digitRightValues"])

        out.append(f'    "digitTopValues": {digit_top_values},\n')
        out.append(f'    "digitBottomValues": {digit_bottom_values},\n')
        out.append(f'    "digitLeftValues": {digit_left_values},\n')
        out.append(f'    "digitRightValues": {digit_right_values}\n')

    elif puzzle_name == "architect":
        tanks_in_rows = result["tanksInRows"]
        tanks_in_columns = result["tanksInColumns"]
        board = result["board"]

        out.append(f'    "tanksInRows": {tanks_in_rows},\n')
        out.append(f'    "tanksInColumns": {tanks_in_columns},\n')

        append_string_board(out, board, safe_board_value)
    elif puzzle_name == "akari":
        board = result["board"]
        append_string_board(out, board, safe_board_value)
    elif puzzle_name == "hitori":
        board = result["board"]
        append_string_board(out, board, safe_board_value)
    elif puzzle_name == "nonogram":
        row_sequences = result.get("rowSequences", [])
        column_sequences = result.get("columnSequences", [])

        out.append(format_sequences("rowSequences", row_sequences, indent="    ", per_line=5, trailing_comma=True))
        out.append(format_sequences("columnSequences", column_sequences, indent="    ", per_line=5, trailing_comma=False))
    elif puzzle_name == "slitherlink":
        board = result["board"]
        append_numeric_board(out, board, safe_slither_value)
    elif puzzle_name == "sudoku":
        board = result["board"]
        append_numeric_board(out, board, safe_slither_value)

    # ---------------------- END PUZZLE SPECIFIC ----------------------

    out.append("}\n")
    return "".join(out)

def format_sequences(key, sequences, indent="    ", per_line=5, trailing_comma=True):
    out = []
    out.append(f'{indent}"{key}" : [\n')

    line = indent * 2
    n = len(sequences)

    for idx, seq in enumerate(sequences):
        line += "["

        if seq:
            line += str(seq[0])
            for num in seq[1:]:
                line += ", " + str(num)

        line += "]"

        if idx != n - 1:
            line += ", "

        if (idx + 1) % per_line == 0 and idx != n - 1:
            out.append(line + "\n")
            line = indent * 2
        else:
            line += " "

    if line.strip() != (indent * 2).strip():
        out.append(line.rstrip() + "\n")

    if trailing_comma:
        out.append(f"{indent}],\n")
    else:
        out.append(f"{indent}]\n")

    return "".join(out)
