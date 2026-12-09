# v1_merge_digits70

## Change

processors/architect/logiMix/ocr_digits.py:
- split_digits: after splitting into column / row clue digits, merge_close_digits
  joins digits whose bbox centres are at most 70 px apart
  (MERGE_MAX_CENTROID_DISTANCE, single linkage); each clue gets a box around
  all its digits and "parts" sorted left to right,
- ocr_clue: reads every digit of a clue with classify_architect_digit and joins
  them (1, 0 -> 10); ocr_top_digits / ocr_left_digits use it.

## Why

Two-digit clues (10, 11, ...) were read as two separate clues (1, 1 / 1, 0):
too many clues, too small sums, so the consistency checks failed, mostly on big
boards (puzzle 56, 34x24). Neighbouring clues are one cell apart (~110-150 px),
digits of one number are much closer, so 70 px separates them safely.

## Conclusions

It works, nothing broken in any feature:
- clue sums consistency: rows = columns 128 -> 106 (22 fixed), columns = houses
  113 -> 93 (20 fixed), rows = houses 112 -> 100 (12 fixed; two-digit row clues
  occur less often than column ones),
- puzzles with any feature wrong: 163 -> 144 (34.2% -> 30.3%),
- difficulty, filename, width unchanged, as expected,
- height: 2 fixed, although merging digits should not change the grid rows -
  to check in compare_with_v0_start.txt (changed scan or manual row?).

What is left in the clue consistency (~93-106): missing clue digits (not
detected at all) and misread digits (e.g. 6 read as 0).

Next: missing / misread clue digits, stars merging, padded rotation for the
ID area; fix or rescan the ~16 broken scans.

## Results (generated 2026-12-09, commit 182d0066, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   33  (  6.9%)
  filename                          :   37  (  7.8%)
  height                            :   23  (  4.8%)
  width                             :   25  (  5.3%)
  rows_columns_sums_consistency     :  106  ( 22.3%)
  rows_sums_houses_consistency      :  100  ( 21.0%)
  columns_sums_houses_consistency   :   93  ( 19.5%)
  pipeline errors                   :   22  (  4.6%)  - counted as wrong everywhere
  puzzles with any feature wrong    :  144  ( 30.3%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :  122  ( 19.1%)
  rows_sums_houses_consistency      :  112  ( 17.6%)
  columns_sums_houses_consistency   :  104  ( 16.3%)
```

Compared with `v0_start` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v0_start.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                             33 (  6.9%)     33 (  6.9%)       0       0   same
filename                               37 (  7.8%)     37 (  7.8%)       0       0   same
height                                 25 (  5.3%)     23 (  4.8%)       2       0   better
width                                  25 (  5.3%)     25 (  5.3%)       0       0   same
rows_columns_sums_consistency         128 ( 26.9%)    106 ( 22.3%)      22       0   better
rows_sums_houses_consistency          112 ( 23.5%)    100 ( 21.0%)      12       0   better
columns_sums_houses_consistency       113 ( 23.7%)     93 ( 19.5%)      20       0   better
```
