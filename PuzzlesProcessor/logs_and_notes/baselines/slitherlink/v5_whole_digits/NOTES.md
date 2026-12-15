# v5_whole_digits

## Change

Board digits are classified whole, not only their part inside the inner square
(processors/slitherlink/logiMix/ocr_board.py):
- `cell_digit`: the inner square (cell minus 25 px) only finds the digit - its largest
  component (area >= 300) is the seed (was `kept[0]`); the digit is the whole connected
  component containing the seed, taken from the cell grown by `DIGIT_AREA_GROW = 0.25`
  on each side; if that component is larger than the cell (`DIGIT_MAX_PART = 1.0`), the part
  in the inner square is used, as before,
- `classify_digit` gets the digit alone (other ink removed),
- `debug_board_digits` replaces `debug_clean_grid`: board/grid_clean.png shows the whole digits.

## Why

A digit is ~90 px high and the inner square 80-90 px. When the grid is slightly off (tilted
scan, cells built from row / column centres) the inner square cut off the bottom of the
digit; `is_three_original` checks exactly the bottom corners, so a cut 3 was read as 2
(2024/01/15_2, w05730: 5 such cells).

## Conclusions

Features: 4 of 559 puzzles (0.7%) wrong (v4: 5). The only change is 2024/01/15_2
(difficulty 0 -> 1, dots 174 -> 176) - that scan was edited again, not an effect of this code.

The change is in the board, which the report does not measure (no manual boards). Board
diff v4 -> v5: 298 cells in 39 puzzles.

| v4 -> v5 | cells |
|---|---|
| 1 -> 2 | 169 |
| 3 -> 2 | 47 |
| 2 -> 3 | 38 |
| 1 -> 3 | 19 |
| 1 / 2 / 3 -> empty | 20 (all 2024/01/15_2, edited scan) |
| other | 5 |

- Clean scans: almost no change (1 cell in 2022/09/38_1, 2025/03/10_2, 2025/11/10_2,
  2026/01/43_2; 4 x 2 -> 3 in 2025/09/51) - the intended fix of cut digits.
- 2024/01/15_2: the board now matches the scan (checked by eye on the debug image).
- Regression: almost all of the 1 -> 2 and 3 -> 2 changes are in scans with hand-drawn
  solution lines and X marks (2022/08, 2023/10, 2023/11, 2024/01, 2024/04, 2024/05 _edited).
  A digit touching a line becomes one component with it; it stays below the cell size,
  so the fallback is not used, and the wider box makes a "1" fail `w < 45` (-> 2) and fills
  the bottom corners of a "3" (-> 2).

Next:
- limit the whole digit to a digit size (e.g. width <= 0.6 x cell, height <= 0.75 x cell)
  instead of the cell size, so a digit joined with a line falls back to its inner part,
- a few manual boards (10-20 puzzles) to measure the board as a feature,
- difficulty: 2022/10/43_1, 2025/07/43_2 (0 / 2), 2024/02/43_1 (1 / 2), 2025/05/3 (2 / 1),
- manual row 2023/01/51 -> 51_edited.

## Results (generated 2026-12-15, manual table 560 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    4  (  0.7%)
  filename                          :    0  (  0.0%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :    4  (  0.7%)
```