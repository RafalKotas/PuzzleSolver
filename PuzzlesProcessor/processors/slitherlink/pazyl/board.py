from processors.slitherlink.pazyl.ocr import classify_slitherlink_cell

def build_slitherlink_board(rows):
    board = []
    for row in rows:
        row_vals = []
        for cell in row:
            val = classify_slitherlink_cell(cell["img"])
            row_vals.append(val)
        board.append(row_vals)
    return board
