# v2_star_max170_all

## Change

`processors/nonogram/logi/ocr_misc.py`: STAR_MAX 155 → 170 (also the max size of a merged box).

## Why

In v1_all most remaining difficulty errors were logiMix puzzles with detected 0: all stars
found, but rejected – logiMix stars are 157–159 px wide (height 138–140), above the 155 limit
(e.g. logiMix 2022/10/42, 2022/10/49, 2022/11/42, 2022/11/49). Earlier logiMix scans had
146–153 px, so the width varies; 170 leaves a margin. Nothing else in the stars area has this
size (grid lines are dropped as noise > 200 px, digits are ~25×46, two stars together > 250).

## Conclusions

- Difficulty errors on the whole set: v1 127 (11.6%) → v2 16 (1.5%).
  The first v2 run gave 46 (4.2%), but 29 of them were damaged scans of logi 2026/10
  ("cannot read the image" – no feature detected at all). After rescanning logi 2026/10
  and fixing the manual table the results were refreshed with --only-compare: 16 left.
- The comparison with v1_all mixes two effects: the code change (STAR_MAX) and the rescans.
  The improvements in filename (72 → 51), height (41 → 12) and width (45 → 16) come only from
  the 29 rescanned puzzles – the code for these features did not change.
- Broken: 1 in filename and 1 in difficulty (details in compare_with_v1_all.txt).
  TODO: check whether they are rescanned logi 2026/10 puzzles (then it is the new scan,
  not the code) or a real side effect of STAR_MAX 170.
- Manual table fixes found thanks to the gallery: logi 2023/11/15 (3 → 4),
  logi 2026/11/15 (4 → 3).
- Remaining 16 difficulty errors:
  - 8 × stars sticking out left of the grid – cut at 🟢.x (e.g. logi 2024/04/31,
    logiMix 2024/07/57, logiMix 2025/11/42) → v3: stars area reaches 200 px further left,
  - 3 × stars above the grid (above 🟢.y), detected 0 (e.g. logi 2025/10/30, logiMix 2022/06/57),
  - 2 × hand-drawn digit in the stars area,
  - 1 × star pieces that do not overlap, only lie close to each other,
  - 1 × broken grid line recognised as a part of a star,
  - 1 × star touching a grid line.
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below); the code is the
  commit "Difficulty v2: STAR_MAX 155 -> 170 ...". logi 2026/10 was rescanned after the
  first run.

## Results (generated 2026-12-06, commit 7f1fa865, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   38  (3.47%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   51  (4.66%)
  difficulty wrong          :   16  (1.46%)
  height wrong              :   12  (1.10%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v1_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v1_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        72 (  6.6%)     51 (  4.7%)      22       1   better, but check broken
difficulty     127 ( 11.6%)     16 (  1.5%)     112       1   better, but check broken
height          41 (  3.7%)     12 (  1.1%)      29       0   better
width           45 (  4.1%)     16 (  1.5%)      29       0   better
```