# v16_smooth_rows

## Change

processors/architect/logiMix/ocr_digits.py:
- smooth_rows(img), the 3rd step of clean_digit (before classifying), row by row:
  1. ink pieces of at most ROW_SHORT_INK = 3 px are erased (frayed edges),
  2. paper gaps of at most ROW_SHORT_GAP = 3 px BETWEEN two ink pieces are filled
     (gaps at the start / end of a row are not, so the outline is not widened),
  3. empty rows / columns at the edges are cut off (the crop gets smaller).

## Why

A 2 with a frayed bottom bar was read as 5: the bottom row had two 2 px stubs and the
row above it 3 pieces with gaps of 3, 2 and 2 px. The rows with more than one run broke
the series of one-run rows from the bottom (0.07 of the height instead of > 0.5).
After smoothing: the bottom row is empty and cut off, the bar is one run again, the
series is 0.60 -> 2. Other test crops (2 3 5 6 8 9, 0 with a speck, earlier 2s) unchanged.

## Conclusions

Good gain, one puzzle broken:
- rows = columns sums 13 -> 9 (5 fixed, 1 broken), columns = houses 8 -> 3 (5 fixed),
  rows = houses 8 -> 9 (0 fixed, 1 broken),
- puzzles with any feature wrong: 18 -> 14 (2.9% -> 2.2%),
- on all 638 scans the consistency checks fail in 0.8-1.7%.
The fixes are column clues only (columns = houses 5 fixed, rows = houses none).
The broken one is most likely one puzzle with a row clue digit damaged by the smoothing
(e.g. a thin end of a stroke of <= 3 px erased) - to check in
compare_with_v15_manual_full.txt (BROKEN) with debug_clue_digits.

What is left: clue sums in 3-9 puzzles, filename 5 (blurry prints).

Next: v17_house_pieces (houses broken into pieces); the broken row clue of v16.