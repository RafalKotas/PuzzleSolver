# v4_stars_up_all

## Change

`processors/nonogram/logi/sections_extraction.py`: `stars_box` reaches up to the top of the
image (STARS_MARGIN_TOP = None), in addition to 200 px left of 🟢 from v3.
The x range is unchanged: 🟢.x − 200 … 🔵.x.

## Why

In v3 3 of the 8 remaining difficulty errors were stars printed above the grid
(above 🟢.y, outside the stars area), detected 0 (e.g. logi 2025/10/30, logiMix 2022/06/57).

## Conclusions

- Experiment, superseded by `v4_stars_above_all`.
- Difficulty errors: 8 → 7 (1 fixed, 0 broken) – only 1 of the 3 "stars above the grid" cases.
  In the other 2 the stars lie above the column clues (right of 🔵.x), outside this area –
  stars can end even above the 3rd clue column.
- Going up to the top of the image did not catch anything star-sized (page headers etc.).
- Next: add a strip above the column clues → `v4_stars_above_all`.

## Results (generated 2026-12-06, commit fff44136, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   38  (3.47%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   51  (4.66%)
  difficulty wrong          :    7  (0.64%)
  height wrong              :   12  (1.10%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v3_stars_left200_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v3_stars_left200_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        51 (  4.7%)     51 (  4.7%)       0       0   same
difficulty       8 (  0.7%)      7 (  0.6%)       1       0   better
height          12 (  1.1%)     12 (  1.1%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```
