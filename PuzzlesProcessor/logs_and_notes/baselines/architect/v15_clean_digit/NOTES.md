# v15_clean_digit

## Change

processors/architect/logiMix/ocr_digits.py:
- clean_digit(img), called first in classify_architect_digit - the digit crop is
  retouched before it is measured:
  1. ink pieces (8-connected) smaller than NOISE_MAX_AREA = 100 px are erased
     (the largest piece, the digit itself, is always kept),
  2. closed paper pockets (4-connected) not touching the crop border and smaller than
     HOLE_FILL_MAX_AREA = 20 px are filled with ink (pinholes in the strokes).
  Real holes of 0 6 8 9 (hundreds of px) and the open notches of 2 / 3 / 5 (touching
  the border) are not changed.
tools/architect/debug_clue_digits.py: measures and saves the retouched digits
(what the classifier sees).

## Why

Specks and pinholes change the run counts the digit tree is built on:
- a 0 (53 x 100 px) had a 64 px speck inside its oval: the middle vertical line crossed
  3 strokes instead of 2, so the 0 went to the 2 3 5 6 8 9 group and could only be
  misread; after the retouch: 2 strokes -> 0,
- pinholes inside a stroke split one run in a row into two.

## Conclusions

It works, nothing broken:
- rows = columns sums 15 -> 12 (3 fixed), rows = houses 10 -> 8 (2 fixed),
  columns = houses 8 -> 7 (1 fixed), 0 broken,
- puzzles with any feature wrong: 19 -> 16 (4.0% -> 3.4%),
- on all 638 scans the consistency checks fail in 1.6-2.4%.

The retouch is also a base for the next rules: they can rely on clean run counts.

What is left (16 puzzles): clue sums in 7-12 puzzles, filename 4 (blurry prints).

Next: the remaining clue errors -

## Results (generated 2026-12-11, commit ad11e7c6, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :    4  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   12  (  2.5%)
  rows_sums_houses_consistency      :    8  (  1.7%)
  columns_sums_houses_consistency   :    7  (  1.5%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   16  (  3.4%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :   15  (  2.4%)
  rows_sums_houses_consistency      :   10  (  1.6%)
  columns_sums_houses_consistency   :   10  (  1.6%)
```

Compared with `v14_two_tolerance5` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v14_two_tolerance5.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                                4 (  0.8%)      4 (  0.8%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          15 (  3.2%)     12 (  2.5%)       3       0   better
rows_sums_houses_consistency           10 (  2.1%)      8 (  1.7%)       2       0   better
columns_sums_houses_consistency         8 (  1.7%)      7 (  1.5%)       1       0   better
```
