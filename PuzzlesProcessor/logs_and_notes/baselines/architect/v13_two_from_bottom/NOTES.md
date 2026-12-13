# v13_two_from_bottom

## Change

processors/architect/logiMix/ocr_digits.py (on top of the v12 tree):
- group ">= 3 strokes on the middle vertical line" (2 3 5 6 8 9):
  - a1) rows with exactly one run counted from the bottom up >= TWO_BOTTOM_MIN (50%)
    of the height -> 2 (bar + diagonal of 2); runs shorter than ROW_MIN_RUN = 3 px are
    ignored and up to SERIES_TOLERANCE = 2 odd rows do not end the series
    (series_from_bottom),
  - a2) the rest by the holes again: 2 -> 8, 1 -> 6 / 9 by the hole position,
    0 -> 3 / 5 (old distinguish_3_5),
  - the v12 gate "< 30% of rows with 2 runs -> 2 / 5" removed.
- group "< 3 strokes" (0 1 4 7) unchanged, only the 3 px minimum run in rows.
tools/architect/debug_clue_digits.py: column 1bottom instead of 1series.

## Why

v12 broke the clue digits in almost every puzzle. On real crops (2 3 5 6 8 9):
- 5 has 38% and 3 has 49% of rows with 2 runs, so the 30% gate sent them to the
  holes branch (no hole -> 3); 2 has 26%,
- the 1-run series of 2 was broken by a 2 px bump on the top edge of its bottom bar
  (only 11% of the height instead of 66%).
Measured on those crops: 2 has a 1-run series from the bottom of 0.66 of the height,
3 5 6 8 9 only 0.10 -> the 50% threshold has a big margin on both sides.

## Conclusions

Much better than v12, but still much worse than the old classifier (v11):
- rows = columns sums 447 -> 268 (v11: 24), rows = houses 444 -> 203 (v11: 17),
  columns = houses 428 -> 202 (v11: 16),
- puzzles with any feature wrong: 467 -> 304 (64.4%; v11: 31, 6.6%),
- against v11: 4-6 fixed per feature, but 190-249 broken.

Group 2 3 5 6 8 9 now works on the test crops, so the remaining errors are most likely
in the group 0 1 4 7 (v12 tree, never measured on real digits):
- 7 needs >= 80% of the rows with one narrow run, but its top bar (wide runs) takes
  part of the rows,
- 4 vs 0 by the stem from the bottom, 0 vs 4 / 7 by the middle strokes.

Next: debug_clue_digits on puzzles with many 0 / 4 / 7, measure the features of real
0 1 4 7 and fix group b, compare again with v11. Until then v11 is the version to use.

## Results (generated 2026-12-11, commit 1d19e41e, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    4  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :  268  ( 56.8%)
  rows_sums_houses_consistency      :  203  ( 43.0%)
  columns_sums_houses_consistency   :  202  ( 42.8%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :  304  ( 64.4%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :  361  ( 56.6%)
  rows_sums_houses_consistency      :  265  ( 41.5%)
  columns_sums_houses_consistency   :  269  ( 42.2%)
```

Compared with `v11_six_single_stroke` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v11_six_single_stroke.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                4 (  0.8%)      4 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          24 (  5.1%)    268 ( 56.8%)       5     249   WORSE
rows_sums_houses_consistency           17 (  3.6%)    203 ( 43.0%)       6     192   WORSE
columns_sums_houses_consistency        16 (  3.4%)    202 ( 42.8%)       4     190   WORSE
```
