# v18_cut_tails

## Change

processors/architect/logiMix/ocr_digits.py, clean_digit - one step added at the end:
1. small ink pieces (< 100 px) removed,
2. small paper pockets (< 20 px) filled,
3. smooth_rows (row stubs <= 3 px erased, gaps <= 3 px filled, edges cropped),
4. NEW: small pieces (< 100 px) removed once more and the crop cut to the ink -
   erasing the stubs in step 3 can cut off a piece that hung on a thin neck.
remove_small_pieces and crop_to_ink split out of clean_digit (used in steps 1 and 4).

## Why

a06651, row 14: the clue 2 had a tail under its bottom bar (rows 79-89 of a 43 x 90 px
crop, 3-6 px wide), joined to the bar only by a 2-3 px thin neck (rows 74-78). The
digit was 90 px high instead of ~74 and the series of one-run rows from the bottom
started at the tail -> read as 5.
Step 3 erases the neck (runs <= 3 px), so the tail becomes a separate ~50 px piece;
step 4 removes it -> 42 x 74 px, series from the bottom 0.58 -> 2.
Earlier test crops (2 3 5 6 8 9, 0 with a speck, three 2s) unchanged.

## Conclusions

It works, nothing broken:
- rows = houses 8 -> 7 (a06651 fixed), other features unchanged,
- puzzles with any feature wrong: 13 (2.1%) unchanged - a06651 still has rows = columns
  sums wrong: its last column clue 4 is read as 6 (another digit error).

What is left (13 puzzles): clue sums rows = columns 9, rows = houses 7, columns = houses 2;
filename 5 (blurry prints).

Next: the 4 read as 6 in a06651 (last column), then the other remaining clue errors
one by one with debug_clue_digits.

## Results (generated 2026-12-12, commit 75bf2eda, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    5  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :    9  (  1.4%)
  rows_sums_houses_consistency      :    7  (  1.1%)
  columns_sums_houses_consistency   :    2  (  0.3%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   13  (  2.1%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :   11  (  1.7%)
  rows_sums_houses_consistency      :    9  (  1.4%)
  columns_sums_houses_consistency   :    4  (  0.6%)
```

Compared with `v17_house_pieces` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v17_house_pieces.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                5 (  0.8%)      5 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency           9 (  1.4%)      9 (  1.4%)       0       0   same
rows_sums_houses_consistency            8 (  1.3%)      7 (  1.1%)       1       0   better
columns_sums_houses_consistency         2 (  0.3%)      2 (  0.3%)       0       0   same
```
