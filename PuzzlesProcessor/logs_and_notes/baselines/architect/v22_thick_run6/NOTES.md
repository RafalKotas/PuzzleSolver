# v22_thick_run6

## Change

processors/architect/logiMix/ocr_digits.py: THICK_RUN 8 -> 6 - in the 2 / 7 rule a row
of the lower 55% counts when it has exactly one ink run of at least 6 px (was 8 px).
TWO_SEVEN_MIN (0.80) unchanged.

## Why

2 read as 3 in 2022/08/48_1_edited (rows 4 and 6), 2024/03/56_edited (row 13) and
2024/03/132 (column 10): the diagonal of 2 narrows to 7 px near the bottom (rows ~55-63
of a 74 px digit, e.g. run 4-11), so 8-9 of the 41 lower rows had no "thick" run; the
share was 0.76-0.79 < 0.80 and the digit fell to the temporary 0 3 8 9 group (no hole -> 3).
Measured on 34 crops with 6 px: 2 and 7 have 0.86-1.00, the closest other digit (3)
at most 0.71; 8 drops from 0.70 to 0.30 (further from this rule). 33 / 34 right (the 8
without its middle link is in the temporary group).

## Conclusions

It works, nothing broken:
- clue sums: rows = columns 6 -> 3, rows = houses 4 -> 2, columns = houses 2 -> 1,
- puzzles with any feature wrong: 11 -> 8 (1.8% -> 1.3%),
- 5 of the 8 are filename errors (blurry prints), only 3 puzzles (< 0.5%) have a clue
  digit error left:
  - 2022/08/13_1_edited - column 11: 7 not detected,
  - 2024/01/56_edited - row 34: 8 read as 0 (8 without its middle link, temporary group),
  - 2026/01/411 - row 15: 3 not detected.

Ideas kept for later (if a 2 fails again): limit the share of thin runs in the lower
part (e.g. <= 20%), or require the runs of the diagonal to touch row to row with
x moving right by 1-2 px.

Next: the two undetected digits (size / position filter), own rules for 0 3 8 9
instead of the temporary hole rules.