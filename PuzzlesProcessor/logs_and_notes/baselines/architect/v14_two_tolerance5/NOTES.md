# v14_two_tolerance5

## Change

processors/architect/logiMix/ocr_digits.py:
- SERIES_TOLERANCE 2 -> 5: the series of rows with exactly one run counted from the
  bottom up (series_from_bottom) may contain up to 5 rows with more runs; they are not
  counted and do not end the series. Used by the rule for 2 (series >= 50% of the
  height) and by the stem of 4 (4 vs 0).
- rest of the digit tree as in v13: group ">= 3 middle strokes": 2 by the series from
  the bottom, 3 5 6 8 9 by the holes (8, 6 / 9, 0 holes -> distinguish_3_5); group
  "< 3": 1 by width, 7 by narrow single runs, 4 / 0 by the stem from the bottom.
tools/architect/debug_clue_digits.py: digit crops saved next to the debug images of the
puzzle (output/architect/.../<puzzle>/clue_digits/: 1:1 crops, big/ 4x, features.csv
with all measurements); column 1bottom.

## Why

In v13 the rule for 2 failed on real scans: the bottom bar of 2 is often broken into
pieces by the scan. Measured on a 2 of a "6" puzzle (54 x 98 px): the bottom row has
2 runs (3 and 5 px), then 10 rows of the bar with 1 run, then 2 rows with 2 runs, then
the diagonal - 3 odd rows, more than the tolerance of 2, so the series ended at 10% of
the height and the 2 was read as 5. With tolerance 5 the series is 60%.
3 5 6 8 9 keep 10% (two runs start right above the bottom arc and come in long series,
the tolerance is used up at once) - the 50% threshold still has a big margin.

## Conclusions

The digit tree is now better than the old classifier (v11):
- rows = columns sums 24 -> 15 (17 fixed, 8 broken), rows = houses 17 -> 10
  (10 fixed, 3 broken), columns = houses 16 -> 8 (13 fixed, 5 broken),
- puzzles with any feature wrong: 31 (v11) -> 19 (6.6% -> 4.0%); v13: 304,
- on all 638 scans the consistency checks fail in only 1.7-2.8%.

Still 3-8 puzzles broken against v11 per feature - digits that the old rules read
right and the tree does not (probably group 0 1 4 7: 7 by narrow single runs needs
>= 80% of the rows, its top bar takes part of them; 4 / 0 by the stem), to check in
compare_with_v11_six_single_stroke.txt (BROKEN) with debug_clue_digits.

What is left: clue sums in 8-15 puzzles, filename 4 (blurry prints).

Next: the broken puzzles against v11 - measure their digits (features.csv), tune
group 0 1 4 7 (seven_narrow, four_stem); then own rule for 3 vs 5.

## Results (generated 2026-12-11, commit 77dac18d, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    4  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   15  (  3.2%)
  rows_sums_houses_consistency      :   10  (  2.1%)
  columns_sums_houses_consistency   :    8  (  1.7%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   19  (  4.0%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :   18  (  2.8%)
  rows_sums_houses_consistency      :   12  (  1.9%)
  columns_sums_houses_consistency   :   11  (  1.7%)
```

Compared with `v11_six_single_stroke` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v11_six_single_stroke.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                4 (  0.8%)      4 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          24 (  5.1%)     15 (  3.2%)      17       8   better, but check broken
rows_sums_houses_consistency           17 (  3.6%)     10 (  2.1%)      10       3   better, but check broken
columns_sums_houses_consistency        16 (  3.4%)      8 (  1.7%)      13       5   better, but check broken
```
