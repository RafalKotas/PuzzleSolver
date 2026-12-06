from processors.slitherlink.logiMix.ocr_dots import crop_inner_square, filter_inner_components
from processors.slitherlink.logiMix.ocr_digits import classify_digit

def detect_board_from_cells(rotated_bin_img_cleaned, cells, height, width):
    digits_flat = []

    for (TL, TR, BL, BR) in cells:
        cell_inner, inner_bbox = crop_inner_square(
            rotated_bin_img_cleaned, TL, TR, BL, BR
        )

        kept, removed, labels = filter_inner_components(cell_inner)

        if len(kept) == 0:
            digits_flat.append(None)
            continue

        comp = kept[0]
        digit = classify_digit(cell_inner, comp["bbox"])
        digits_flat.append(digit)

    # reshape flat list into [height][width]
    board = []
    idx = 0
    for r in range(height):
        row = []
        for c in range(width):
            row.append(digits_flat[idx])
            idx += 1
        board.append(row)

    return board


