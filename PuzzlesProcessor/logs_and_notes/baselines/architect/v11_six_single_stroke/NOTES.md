# v11_six_single_stroke

## Change

processors/architect/logiMix/ocr_digits.py:
- is_six_by_single_stroke: in the rows at 20-30% of the digit height (SIX_BAND)
  counts the ink runs (count_strokes_in_column on a row); if at least half of
  those rows (SIX_MIN_SINGLE = 0.5) have exactly one run -> 6
  (6 has only its left stroke there, 0 both sides of the oval),
- classify_architect_digit: the rule is checked in the "one hole" branch before
  "hole height > 45% -> 0".
tools/architect/debug_clue_digits.py (new, no effect on results): measurements and
crops of every clue digit of one scan.

## Why

6 was often read as 0: the lower loop of 6 is large, its hole is often > 45% of the
digit height, and the "large hole -> 0" rule is checked before the position of the
hole (the 6 rule).

## Conclusions

No effect at all: every number identical to v10, also on all 638 scans - the rule did
not fire even once. To check with debug_clue_digits on a puzzle with 6 read as 0:
- was the new ocr_digits.py used in the measurement ("rule for 6 present"),
- does the 20-30% band of a real 6 cross one run, or two (e.g. the end of the top
  hook reaching down on the right)?
Then move / narrow the band or change the rule, measured on real 6 and 0.

Puzzles with any feature wrong: 31 (6.6%), unchanged.

## Results (generated 2026-12-10, commit dc200dd4, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    4  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   24  (  5.1%)
  rows_sums_houses_consistency      :   17  (  3.6%)
  columns_sums_houses_consistency   :   16  (  3.4%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   31  (  6.6%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :   27  (  4.2%)
  rows_sums_houses_consistency      :   19  (  3.0%)
  columns_sums_houses_consistency   :   19  (  3.0%)
```

Compared with `v10_filename_group` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v10_filename_group.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                4 (  0.8%)      4 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          24 (  5.1%)     24 (  5.1%)       0       0   same
rows_sums_houses_consistency           17 (  3.6%)     17 (  3.6%)       0       0   same
columns_sums_houses_consistency        16 (  3.4%)     16 (  3.4%)       0       0   same
```
