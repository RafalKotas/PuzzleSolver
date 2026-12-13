# v6_seven_middle_strokes

## Change

processors/architect/logiMix/ocr_digits.py:
- count_strokes_in_column: number of separate ink runs in one pixel column
  (runs shorter than MIN_STROKE = 2 px ignored),
- middle_strokes: median of that number over the middle columns of the digit
  (MIDDLE_BAND = 40-60% of the width),
- classify_architect_digit: new rule just before the 3 / 5 fallback
  (distinguish_3_5): middle_strokes <= 2 -> 7 (a vertical line through the middle
  crosses the top bar and the diagonal of 7, but the top, middle and bottom strokes
  of 3 / 5). The old 7 rule (top bar: 4 of 5 top rows with >= 85% ink) stays first.

## Why

7 was often read as 3: the only test for 7 (top bar rule) is very strict - a speck
above the bar, a thin, slanted or rounded bar is enough to miss it. A digit with no
hole that is not 1 / 2 / 7 falls into the 3 / 5 fallback, and 7 has one ink piece in
its right half -> 3 (the sum too small by 4).
Examples: a06400 (rows 1 and 11), a06434 (last row), a06435 (row 3),
a06409 (last column).

## Conclusions

The biggest improvement so far, below the 10% goal (planned for 2026-12-12):
- puzzles with any feature wrong: 110 -> 46 (23.3% -> 9.7%),
- rows = columns sums: 87 -> 28 (59 fixed), rows = houses: 64 -> 19 (45 fixed),
  columns = houses: 52 -> 21 (31 fixed); 0 broken,
- other features unchanged, as expected,
- on all 639 scans the consistency checks fail in only 3.4-5.0%.

What is left:
- clue digits (28 rows = columns sums wrong): e.g. 8 read as 3 when its holes are not
  found (a06434, first row - the new rule does not help there: 3 strokes in the
  middle), clue digits not detected at all; to check in the gallery which errors
  are left,
- filename 14 (3.0%) - unchanged since v2,
- the new rule takes everything with <= 2 middle strokes that reached the fallback
  (e.g. 4 without a detected hole would now be 7 instead of 3 / 5) - watch for it.

Next: look at the remaining clue errors in problems.html (group them), then filename.

## Results (generated 2026-12-10, commit 840e9b61, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :   14  (  3.0%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   28  (  5.9%)
  rows_sums_houses_consistency      :   19  (  4.0%)
  columns_sums_houses_consistency   :   21  (  4.4%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   46  (  9.7%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 639 scans
  rows_columns_sums_consistency     :   32  (  5.0%)
  rows_sums_houses_consistency      :   22  (  3.4%)
  columns_sums_houses_consistency   :   25  (  3.9%)
```

Compared with `v5_star_merge` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v5_star_merge.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              0 (  0.0%)      0 (  0.0%)       0       0   same
filename                               14 (  3.0%)     14 (  3.0%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          87 ( 18.4%)     28 (  5.9%)      59       0   better
rows_sums_houses_consistency           64 ( 13.5%)     19 (  4.0%)      45       0   better
columns_sums_houses_consistency        52 ( 11.0%)     21 (  4.4%)      31       0   better
```
