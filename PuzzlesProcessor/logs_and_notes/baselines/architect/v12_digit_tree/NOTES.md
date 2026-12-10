# v12_digit_tree

## Change

processors/architect/logiMix/ocr_digits.py - classify_architect_digit rewritten as a
decision tree on ink runs (sketch by hand):
- a) middle vertical line (middle_strokes) crosses >= 3 strokes: 2 3 5 6 8 9
  - aa) < 30% of the rows with exactly 2 runs: 2 / 5 - longest unbroken series of
    1-run rows >= 60% of the height -> 2, else 5,
  - ab) >= 30% of the rows with 2 runs: by the holes - 0 -> 3, 2 -> 8,
    1 -> 6 (hole centre in the lower half) / 9,
- b) < 3 strokes: 0 1 4 7 - width < 35 px -> 1; >= 80% of the rows with one run
  narrower than 30% of the width -> 7; series of rows from the bottom with one run
  narrower than 25% of the width >= 20% of the height -> 4; else 0.
- digit_features: the measurements of the tree (used also by the debug tool);
  old rules (top bar 7, bottom bar 2, distinguish_3_5, 6 rule of v11) removed.
tools/architect/debug_clue_digits.py: prints all tree features of every clue digit.

## Why

The rule-by-rule classifier was patched case by case (7 in v6, 6 in v11 without
effect) and everything that matched no rule fell into 3 / 5. A tree on simple,
measurable features should be easier to tune and later to replace by a trained
classifier.

## Conclusions

Failed completely - clue digits broken in almost every puzzle:
- rows = columns sums 24 -> 447 wrong (425 broken), rows = houses 17 -> 444,
  columns = houses 16 -> 428,
- puzzles with any feature wrong: 31 -> 467 (6.6% -> 98.9%),
- other features unchanged (they do not use this classifier).

Tested only on digits rendered from fonts before; on real scans the thresholds do
not hold. Suspected (to confirm with debug_clue_digits): branch a - e.g. 3 has only
~11-31% of rows with 2 runs (open left side), so it falls into aa (2 / 5); the
2 / 5 split by the 1-run series may also be wrong on real prints.

Next: measure the tree features of real digits (debug_clue_digits on a few puzzles,
all digits 0-9), fix branch a (and check b), compare again with v11.
Until then v11 is the version to use.

## Results (generated 2026-12-10, commit 666acc71, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    4  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :  447  ( 94.7%)
  rows_sums_houses_consistency      :  444  ( 94.1%)
  columns_sums_houses_consistency   :  428  ( 90.7%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :  467  ( 98.9%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :  611  ( 95.8%)
  rows_sums_houses_consistency      :  602  ( 94.4%)
  columns_sums_houses_consistency   :  583  ( 91.4%)
```

Compared with `v11_six_single_stroke` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v11_six_single_stroke.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                4 (  0.8%)      4 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          24 (  5.1%)    447 ( 94.7%)       2     425   WORSE
rows_sums_houses_consistency           17 (  3.6%)    444 ( 94.1%)       1     428   WORSE
columns_sums_houses_consistency        16 (  3.4%)    428 ( 90.7%)       3     415   WORSE
```
