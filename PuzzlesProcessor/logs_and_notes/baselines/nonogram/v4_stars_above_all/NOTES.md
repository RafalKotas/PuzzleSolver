# v4_stars_above_all

## Change

`processors/nonogram/logi/sections_extraction.py`:
- `stars_box`: x from 🟢.x − 200 to 🔵.x + 300 (STARS_MARGIN_RIGHT), y from the top of the
  image (STARS_MARGIN_TOP = None) to 🔴.y,
- new `stars_masked_box`: the part right of 🔵.x and below 🔵.y (column clues),
- `extract_stars_area`: crops stars_box and blanks the stars_masked_box part (on a copy,
  bin_full is not changed).

## Why

In v3 3 of the 8 remaining difficulty errors were stars printed above the grid, in the white
strip above the column clues – sometimes ending only above the 3rd clue column, detected 0
(e.g. logi 2025/10/30, logiMix 2022/06/57). `v4_stars_up_all` (only upwards, x up to 🔵.x)
fixed just 1 of them.

## Conclusions

- Difficulty errors: 8 → 5 (0.7% → 0.46%), 3 fixed, 0 broken – all 3 "stars above the grid"
  cases solved; nothing star-sized caught above the grid or above the column clues.
- Other features unchanged (only the stars area changed).
- History of difficulty errors on the whole set (1095 puzzles):
  old code 171 (15.6%) → v1 127 (11.6%) → v2 16 (1.5%, after rescan + manual fixes)
  → v3 8 (0.7%) → v4 5 (0.46%).
- Remaining 5 – each one of a kind, no simple common fix:
  - 2 × hand-drawn digit in the stars area,
  - 1 × star pieces that do not overlap, only lie close to each other
    → merging with a few px tolerance,
  - 1 × broken grid line recognised as a part of a star,
  - 1 × star touching a grid line (one component, too big).
- Difficulty is good enough for now (< 1%); next target: filename (51, 4.7%) or
  height / width (12 / 16).

## Results (generated 2026-12-06, commit 9efccbf0, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   38  (3.47%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   51  (4.66%)
  difficulty wrong          :    5  (0.46%)
  height wrong              :   12  (1.10%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v3_stars_left200_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v3_stars_left200_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        51 (  4.7%)     51 (  4.7%)       0       0   same
difficulty       8 (  0.7%)      5 (  0.5%)       3       0   better
height          12 (  1.1%)     12 (  1.1%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```
