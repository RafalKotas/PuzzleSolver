# v7_digit_sizes

## Change

- processors/architect/logiMix/pipeline.py, get_architect_params: clue digit size limits
  widened around the measured sizes (with a margin for the rotation and print):
  - "6" puzzles: w 25-60 -> 22-70, h 90-100 -> 85-115,
  - other puzzles: w 20-45 -> 18-58, h 70-80 -> 65-90.
- processors/architect/logiMix/ocr_digits.py, split_digits: after merging the digits
  into numbers, only clues at most CLUE_MAX_GAP = 100 px from the grid are kept
  (vertical gap for column clues, horizontal gap for row clues).

## Why

Some clue digits were not detected at all - their size was just outside the filter:
- 2023/10/13_3_edited: 4 in the 7th column is 48 px wide (max_w was 45; other digits
  41-43 x 74-76 px),
- 2025/03/6: digits of "6" puzzles are 54-56 x 98-101 px; on a tilted scan the
  rotation (nearest neighbour) changes the height by 1-2 px, so 3 in the 8th column
  was above max_h = 100.
The gap check should stop the wider filter from taking other components as clues.

## Conclusions

Small gain, but with side effects - not clean:
- puzzles with any feature wrong: 46 -> 43 (9.7% -> 9.1%),
- missing digits found: rows = columns sums 4 fixed, rows = houses 2 fixed,
  columns = houses 5 fixed,
- but broken: difficulty 1, rows = columns sums 3, columns = houses 5.
  Cause (6 puzzles, e.g. 2022/12/41_1_edited, 2023/10/48_1_edited,
  2024/01/48_1_edited, 2024/02/34_1_edited, 2024/03/48_1_edited): a piece of a star
  passes the wider digit filter, lies just above the grid top (vertical gap < 100 px)
  and becomes an extra column clue "7" - one column too many, column sum + 7, the star
  without that piece (92-115 x 128 instead of ~145 x 128), and the content box for the
  stars starts almost at the left image border.
  The gap check alone is not enough: the position ALONG the grid must be checked too.

Next: v8 - column clues only above the grid columns, row clues only next to the grid
rows; content box from the clues / grid / ID edges.

## Results (generated 2026-12-10, commit d8bc3fd7, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    1  (  0.2%)
  filename                          :   14  (  3.0%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   27  (  5.7%)
  rows_sums_houses_consistency      :   17  (  3.6%)
  columns_sums_houses_consistency   :   21  (  4.4%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   43  (  9.1%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 639 scans
  rows_columns_sums_consistency     :   32  (  5.0%)
  rows_sums_houses_consistency      :   20  (  3.1%)
  columns_sums_houses_consistency   :   26  (  4.1%)
```

Compared with `v6_seven_middle_strokes` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v6_seven_middle_strokes.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      1 (  0.2%)       0       1   WORSE
filename                               14 (  3.0%)     14 (  3.0%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          28 (  5.9%)     27 (  5.7%)       4       3   better, but check broken
rows_sums_houses_consistency           19 (  4.0%)     17 (  3.6%)       2       0   better
columns_sums_houses_consistency        21 (  4.4%)     21 (  4.4%)       5       5   same
```
