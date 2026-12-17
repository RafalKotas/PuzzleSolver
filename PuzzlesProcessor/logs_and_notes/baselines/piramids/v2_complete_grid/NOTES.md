# v2_complete_grid

## Change

The grid is completed from the detected cells instead of grouping only what was found:
- processors/piramids/logiMix/ocr_board.py: `complete_grid` (+ `cell_pitch`, `line_centres`):
  1. pitch = median distance between neighbouring detected cells (in x and in y),
  2. n = frame width / pitch_x = frame height / pitch_y (rounded); square, 4 <= n <= 8,
  3. every detected cell gets its column / row from its position in the frame,
  4. column / row centres = median of the detected cells in it, else the regular position,
  5. n x n cells: detected ones keep their bbox ("detected": True), missing ones get a bbox
     of the median cell size ("detected": False).
  None when the grid cannot be determined -> the old `group_cells_into_rows`.
- processors/piramids/logiMix/pipeline.py: `complete_grid` after `find_grid_cells`;
  STEP_16 shows the detected cells, new STEP_16b_grid_completed.png all cells (detected green,
  computed orange); `review` has `cells_detected`.
- tools/piramids: `cells_detected` column in the detected CSV, computed cells drawn orange,
  "grid cells: 49 (detected 23)" on the card; CACHE_VERSION 2.

The rotation angle from the grid edges (v1) is kept.

## Why

2026/01/50_1 (and 2026/10/17_4 since v1) failed with IndexError in `assign_digits_to_grid`:
the rows had different lengths, so `rows[-1][col]` / `rows[0][col]` went out of range.
In 50_1 the inner lines are broken in the scan (motion blur in the bottom-left part), the
neighbouring cells merge into large black areas and `find_grid_cells` drops them as too large:
only 23 of 49 cells were found (rows 7, 7, 4, 3, 1, 1, 0). The outer frame and the cell pitch
(~204 px on the test image in both directions) are still clear.

## Conclusions

40 of 858 (4.7%), was 42 in v1 (39 in v0). Height / width and pipeline errors: 0.

- 2026/01/50_1 fixed: 7x7, p06082, difficulty 2; 23 detected + 26 computed cells.
  Clues: top 4...323, left 4.....5, right .564.31 match the scan; bottom ..6.... - the "5"
  under column 2 (blurred in the scan) is missing.
- 2026/10/17_4 fixed: all 25 cells were detected there, so the v1 crash came from
  `group_cells_into_rows` (tolerance 20 px against the first cell of a row), not from missing
  cells. complete_grid places the cells by their position in the frame, so it does not happen.
- The 3 grids with missing cells from v0 are complete now: 2022/12/17_3 (23 + 2),
  2024/01/8_2 (14 + 2), 2025/12/36_2 (34 + 2); their size and clues did not change.
- Nothing else changed against v1 (same values for all other puzzles).
- Remaining errors:
  - difficulty 31 - only stars: 24 x 2 -> 1 (mostly 23_1 / 23_3), 7 x -> 0,
  - filename 10 - character OCR: 8->0 x3, 6->5 x3, 5->2 x2, 0->3 x2, 8->4, 9->3, 3->2;
    still 1 more than v0 (the v1 rotation change), 2026/01/50_2 and 2026/11/31_2 with
    several wrong characters.

Next:
- filename OCR: holes for 8 / 0 / 6 / 9 (as in the nonogram), so it does not depend on
  tenths of a degree,
- stars on 23_1 / 23_3: look at the review images,
- later: compare the clues (7 read as 8, missing blurred digits).

## Results (generated 2026-12-16, manual table 858 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   31  (  3.6%)
  filename                          :   10  (  1.2%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   40  (  4.7%)
```
