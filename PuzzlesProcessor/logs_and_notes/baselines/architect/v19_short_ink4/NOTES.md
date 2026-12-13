# v19_short_ink4

## Change

processors/architect/logiMix/ocr_digits.py: ROW_SHORT_INK 3 -> 4 - smooth_rows (part of
clean_digit) erases ink pieces of up to 4 px in a row (was 3 px). The gap filling
(ROW_SHORT_GAP = 3) unchanged.

## Why

An attempt to remove more frayed edges and stubs (e.g. bits under the bottom bar of 2)
that were still splitting rows into several runs after v16 / v18.

## Conclusions

Mixed result, reverted:
- rows = houses 7 -> 6 (1 fixed), but rows = columns sums 9 -> 10 (1 fixed, 2 broken)
  and columns = houses 2 -> 4 (2 broken),
- puzzles with any feature wrong: 13 -> 14 (2.1% -> 2.2%) - worse overall.
4 px is too close to the thin real parts of a digit (ends of arcs in the top / bottom
rows): erasing them changed the run counts of correct digits.

ROW_SHORT_INK back to 3 in the next version; v20 is compared with v18, not with v19.

## Results (generated 2026-12-12, commit 52d90670, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    5  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   10  (  1.6%)
  rows_sums_houses_consistency      :    6  (  1.0%)
  columns_sums_houses_consistency   :    4  (  0.6%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   14  (  2.2%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :   12  (  1.9%)
  rows_sums_houses_consistency      :    8  (  1.3%)
  columns_sums_houses_consistency   :    6  (  0.9%)
```

Compared with `v18_cut_tails` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v18_cut_tails.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                5 (  0.8%)      5 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency           9 (  1.4%)     10 (  1.6%)       1       2   WORSE
rows_sums_houses_consistency            7 (  1.1%)      6 (  1.0%)       1       0   better
columns_sums_houses_consistency         2 (  0.3%)      4 (  0.6%)       0       2   WORSE
```
