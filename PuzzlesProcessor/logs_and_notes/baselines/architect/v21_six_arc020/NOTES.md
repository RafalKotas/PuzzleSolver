# v20_digit_rules

## Change

processors/architect/logiMix/ocr_digits.py - classify_architect_digit rewritten as
rules on ink runs in rows / columns (after clean_digit), checked in this order:
- 1 / 4: >= FULL_COLS_MIN = 4 columns with > 90% of the height in ink (stem of 1 /
  vertical stroke of 4); rows with >= 2 runs >= 0.25 -> 4, else 1,
- 2 / 7: >= TWO_SEVEN_MIN = 0.80 of the rows of the lower 55% with exactly one run of
  at least THICK_RUN = 8 px; rows with 2 runs in the top 35% >= 0.55 -> 2, else 7,
- 5 / 6: in the top 35% a row with one run ending at most 35% of the width from the left
  (left stroke only); rows with 2 runs in the top 25% >= SIX_ARC_MIN = 0.55 -> 6, else 5,
- 0 / 3 / 8 / 9: TEMPORARY by the holes (2 -> 8, 1 high -> 0 / lower -> 9, none -> 3).
The old tree (middle vertical strokes, series from the bottom, stem of 4,
distinguish_3_5) removed; ROW_SHORT_INK back to 3 (v19 reverted).
tools/architect/debug_clue_digits.py: prints / saves the new features.

## Why

The remaining errors were digits damaged by the print, which the old rules could not
handle: 2 with an incomplete bottom bar or a "teardrop", 4 without the bar closing its
triangle or with a smudge inside, 6 with its lower loop not closed (no hole -> 5 or 3),
7 without its top bar (narrow -> 1), 8 without the middle link.
The new rules use features that survive such damage. Thresholds measured on 30 real /
rendered crops (29 right; the 8 without the middle link is in the temporary group).

## Conclusions

A big temporary step back:
- clue sums: rows = columns 9 -> 301 (295 broken), rows = houses 7 -> 230,
  columns = houses 2 -> 241,
- puzzles with any feature wrong: 13 -> 355 (2.1% -> 56.6%).
Main cause (seen in the gallery): 6 vs 5 - many real 6s have fewer rows with 2 runs in
the top 25% than the test crops (0.61-0.79), so they fell below SIX_ARC_MIN = 0.55 and
were read as 5; 5s have 0.0 there.

Next: v21 - SIX_ARC_MIN 0.55 -> 0.20 (big margin to the 5s), then the remaining
errors one by one with debug_clue_digits.

## Results (generated 2026-12-13, commit f834a4f0, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    5  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :    6  (  1.0%)
  rows_sums_houses_consistency      :    4  (  0.6%)
  columns_sums_houses_consistency   :    2  (  0.3%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   11  (  1.8%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :    8  (  1.3%)
  rows_sums_houses_consistency      :    6  (  0.9%)
  columns_sums_houses_consistency   :    4  (  0.6%)
```

Compared with `v18_cut_tails` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v18_cut_tails.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                5 (  0.8%)      5 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency           9 (  1.4%)      6 (  1.0%)       6       3   better, but check broken
rows_sums_houses_consistency            7 (  1.1%)      4 (  0.6%)       5       2   better, but check broken
columns_sums_houses_consistency         2 (  0.3%)      2 (  0.3%)       1       1   same
```
