# v4_two

## Change

Filename OCR: a 2 is recognized by its diagonal stroke instead of its wide bottom rows.
- processors/common/ocr_two.py (new): `has_two_diagonal`. From the bottom up, a connected chain
  of short horizontal ink runs:
  - each run 12-50 % of the digit width (TWO_RUN_MIN / MAX),
  - each run touches the run below it and starts at the same x or right of it
    (1 px back allowed - scan noise); the same start x for at most 20 % of the height,
  - the chain is at least 40 % of the digit height long (followed up to 60 %),
  - the bottom run lies whole in the left half (x0 and x1 <= w / 2), the top run starts in
    the right half,
  - right below the bottom run: the bottom bar (a run >= 60 % of the width, within 15 % of the
    height, in the bottom 20 % of the digit) - keeps a 4 (its crossbar is higher) and a 7
    (no bar) from being a 2.
- processors/common/ocr_digits_common.py: `two_rule` parameter in `classify_digit_by_stats` and
  `recognize_filename_digits`: "bottom" (old rule, default - other puzzles unchanged) or
  "diagonal" (`has_two_diagonal`).
- processors/piramids/logiMix/pipeline.py: `recognize_filename_digits(..., "p", two_rule="diagonal")`.

## Why

The old rule ("3 of the bottom 7 rows are ink across >= 80 % of the width") also fires for a
bold 3 / 5: their rounded bottom is that wide a few px above the bottom. 2026/02/50_1 p06133:
the first 3 had 0.84 / 0.88 / 0.92 in rows 3-5 from the bottom -> 3 rows -> "2" (the second 3
only 1 row). Since v1 (rotation from the grid edges) one px more of ink was enough to cross the
threshold. The upper arc of a 2 and a 3 is almost the same; only a 2 has the diagonal rising
from its bottom bar to the right.

Development (checked on the review crops, scaled back to the scan size):
- first version: runs 20-45 % of the width - the steep lower end of the diagonal is only as wide
  as the stroke (~0.17 of the width) and the middle of a small 2 up to 0.46 -> widened to 12-50 %;
  a 4 passed (the same diagonal above its crossbar) -> bottom bar in the bottom 20 %;
- a 0 passed (p05463, p05571, p05970): a 1-px gap split its bottom arc, the right part
  (x 12-21 of 27, x0 just left of the middle) started a chain along the right side of the oval
  -> the bottom run must lie whole in the left half (x1 too).
Result on the crops: every 2 found, no other digit (0, 3, 4, 5, 6, 7, 8, 9, 1).

## Conclusions

9 of 858 (1.0%), was 12 (1.4%) in v3.

- Filename 7 (was 10): 3 fixed, exactly the "X -> 2" cases: 2023/10/50_2 (p05395, 5 -> 2),
  2024/03/58_2 (p05562, 5 -> 2), 2026/02/50_1 (p06133, 3 -> 2). No regressions - only these
  3 filenames changed against v3 (clues use their own OCR call and are identical).
- Remaining filename errors:
  - 8 -> 0 x3 (2022/08/17_4, 2023/10/17_4, 2026/01/50_2),
  - 8 -> 4 (2023/01/50_2: an 8 with a straight right side has 3 full columns in the right half,
    the 4 rule catches it; its two loops are ~0.10 and ~0.15 of the box, a 4 has one ~0.10) -> v5,
  - 6 -> 5 x3, 9 -> 3, 0 -> 3 x2 (2026/01/50_2 and 2026/11/31_2: several characters wrong).
- Difficulty 2 (2023/11/23_1, 2024/01/23_3) - unchanged, small pieces of broken stars.

Next:
- v5: a digit with two big inner holes (each >= 8 % of its box) is an 8, not a 4,
- 8 -> 0 (one of the two holes lost in the binarization?), 6 -> 5.

## Results (generated 2026-12-17, manual table 858 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    2  (  0.2%)
  filename                          :    7  (  0.8%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :    9  (  1.0%)
```
