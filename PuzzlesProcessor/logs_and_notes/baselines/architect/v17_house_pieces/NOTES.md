# v17_house_pieces

## Change

processors/architect/logiMix/ocr_board.py:
- house_from_pieces(stats, centroids, roi_shape): when no whole house (one component
  >= 2000 px) is found in a cell, the pieces of a broken house icon are joined:
  - pieces: components of at least HOUSE_PIECE_MIN_AREA = 150 px that do not touch the
    cell border (grid line fragments do, the house stands in the middle),
  - at least 2 pieces, their common box with both sides in [HOUSE_MIN_SIDE = 65,
    HOUSE_MAX_SIDE = 130] px and their total area >= HOUSE_PIECES_MIN_AREA = 1500 px
    -> one house (box around the pieces, area = their sum).
- detect_houses_in_backgrounds calls it for cells without a whole house.

## Why

a06713 (last row, 2nd column): the house icon was broken by the scan into two pieces
(roof with part of the wall ~1760 px, left wall ~980 px, estimated from the gallery
board at ~0.52 scale), each below the 2000 px limit, so the house was missed.
Measured on the other 66 houses of that puzzle: very regular, ~88-92 x 90-92 px,
area ~2700-3000 px; the two pieces together have the same box and area as a whole house.

## Conclusions

It works, nothing broken:
- rows = houses 9 -> 8, columns = houses 3 -> 2 (1 fixed each - a06713),
- rows = columns sums unchanged (houses do not affect it), as expected,
- puzzles with any feature wrong: 14 -> 13 (2.2% -> 2.1%),
- no false houses from joined specks (0 broken).

What is left (13 puzzles): clue sums rows = columns 9, rows = houses 8, columns = houses 2;
filename 5 (blurry prints); the row clue broken in v16.

Next: the remaining clue errors (mostly row clues), one by one with debug_clue_digits.