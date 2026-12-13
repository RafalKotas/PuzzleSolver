# v0_first200

## Change

None – starting point (state after the reorganization and the batch file selection).

Difficulty (`processors/nonogram/logi/ocr_misc.py`): number of connected components in the
stars area whose width and height are both in 80–155 px.

## Why

Reference for the next versions. Selection: logi + logiMix, the first 200 puzzles
(logi 2023/10 – about 2024/06).

## Conclusions

- Difficulty is the weakest feature (27 of 200 wrong in the first run).
- Main causes seen in difficulty.html: stars printed with breaks fall apart into pieces
  (each piece too small, e.g. 79×95 + 58×61 in 2023/10/3_1, 78×94 + 60×60 in 2023/10/13),
  so they are not counted.
- The manual table had an error: logi 2023/11/15 has 4 stars, not 3 (fixed after v1).

## Results (generated 2026-12-06, commit d2fed376)

Selection: source=logi,logiMix, limit=200

```
SUMMARY
  filename wrong length     :    5  (2.50%)
  filename wrong characters :    5  (2.50%)
  filename wrong (together) :   10  (5.00%)
  difficulty wrong          :   28  (14.00%)
  height wrong              :    5  (2.50%)
  width wrong               :    5  (2.50%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```
