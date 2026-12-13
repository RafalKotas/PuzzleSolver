# v8_clues_in_grid_range

## Change

- processors/architect/logiMix/ocr_digits.py, split_digits(digits, region_left, region_top,
  region_right=None, region_bottom=None): besides the gap to the grid (CLUE_MAX_GAP =
  100 px), the position ALONG the grid is checked:
  - column clue: centre between the left and right grid edge (above some column),
  - row clue: centre between the top and bottom grid edge (next to some row).
- processors/architect/logiMix/pipeline.py: passes the right and bottom grid edge to
  split_digits.
- processors/architect/logiMix/ocr_stars.py, content_box (the box outside which stars
  are searched), defined explicitly:
  x0 = leftmost pixel of the row clues, y0 = topmost pixel of the column clues,
  x1 = rightmost pixel of the grid, y1 = bottom pixel of the filename
  (grid edge when there are no clues / no filename). Its own gap check removed -
  it uses the clean clues from split_digits.

## Why

After v7 (wider digit filter) a piece of a star passed as a digit, lay just above the
grid top (gap < 100 px) and became an extra column clue "7": one column clue too many,
column sum + 7, the star without that piece, and a content box starting almost at the
left image border. 6 puzzles, e.g. 2022/12/41_1_edited, 2023/10/48_1_edited,
2024/01/48_1_edited, 2024/02/34_1_edited, 2024/03/48_1_edited.
The stars are left of the grid columns and above the grid rows, so the position along
the grid separates them from the clues.

## Conclusions

It works, all v7 side effects removed, nothing broken:
- difficulty 1 -> 0 (the star has its piece back),
- rows = columns sums 27 -> 24 (3 fixed), columns = houses 21 -> 16 (5 fixed),
- puzzles with any feature wrong: 43 -> 41 (9.1% -> 8.7%),
- v6 -> v8 together: 46 -> 41, so the wider digit filter (v7) + this fix gained
  5 puzzles without breaking any.

What is left:
- clue sums: rows = columns 24, rows = houses 17, columns = houses 16 (3.4-5.1%) -
  misread digits (e.g. 8 read as 3 when its holes are not found) and houses not found;
  to group in problems.html,
- filename 14 (3.0%) - unchanged since v2.

Next: group the remaining clue / house errors, then filename.

## Results (generated 2026-12-10, commit f0b14e1e, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :   14  (  3.0%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   24  (  5.1%)
  rows_sums_houses_consistency      :   17  (  3.6%)
  columns_sums_houses_consistency   :   16  (  3.4%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   41  (  8.7%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 639 scans
  rows_columns_sums_consistency     :   28  (  4.4%)
  rows_sums_houses_consistency      :   20  (  3.1%)
  columns_sums_houses_consistency   :   20  (  3.1%)
```

Compared with `v7_digit_sizes` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v7_digit_sizes.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              1 (  0.2%)      0 (  0.0%)       1       0   better
filename                               14 (  3.0%)     14 (  3.0%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          27 (  5.7%)     24 (  5.1%)       3       0   better
rows_sums_houses_consistency           17 (  3.6%)     17 (  3.6%)       0       0   same
columns_sums_houses_consistency        21 (  4.4%)     16 (  3.4%)       5       0   better
```
