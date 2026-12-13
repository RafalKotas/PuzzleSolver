# v3_stars_left200_all

## Change

`processors/nonogram/logi/sections_extraction.py`: `stars_box` reaches STARS_MARGIN_LEFT = 200 px
left of 🟢 (clamped at 0).

## Why

In v2 8 of the 16 remaining difficulty errors were stars sticking out left of the grid:
the stars area ended at 🟢.x, so 1–2 stars were cut and rejected
(logi 2024/04/31: piece 60×96; logiMix 2024/07/57: 115×134 counted, 1 star missing;
logiMix 2025/11/42: pieces 61×108 and 60×105).

## Conclusions

- Difficulty errors on all logi + logiMix: 16 → 8 (1.5% → 0.7%), 8 fixed, 0 broken.
  All 8 cases of stars sticking out left of the grid are solved; the wider area did not
  catch anything star-sized on the left side of the scans.
- Other features unchanged (as expected – only the stars area changed).
- Detection errors: 0 (logi 2026/10 rescanned before this run).
- History of difficulty errors on the whole set (1095 puzzles):
  old code 171 (15.6%) → v1 128 (11.7%) → v2 46 (4.2%, 29 of them damaged scans)
  → v2 after rescan + manual table fixes 16 (1.5%) → v3 8 (0.7%).
- Remaining 8:
  - 3 × stars above the grid – they lie above 🟢.y, outside the stars area, detected 0
    (e.g. logi 2025/10/30, logiMix 2022/06/57) → possible v4: extend the area upwards,
    careful with page headers / other puzzles above the grid on logiMix scans,
  - 2 × hand-drawn digit in the stars area counted as a star,
  - 1 × star pieces that do not overlap, only lie close to each other
    → merging with a few px tolerance,
  - 1 × broken grid line recognised as a part of a star,
  - 1 × star touching a grid line (one component, too big).
- The baseline was created before the commit ("UNCOMMITTED CHANGES" above);
  the code is the commit "Difficulty v3: stars area reaches 200 px left of the grid".

## Results (generated 2026-12-06, commit 0c72e369, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   38  (3.47%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   51  (4.66%)
  difficulty wrong          :    8  (0.73%)
  height wrong              :   12  (1.10%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v2_star_max170_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v2_star_max170_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        51 (  4.7%)     51 (  4.7%)       0       0   same
difficulty      16 (  1.5%)      8 (  0.7%)       8       0   better
height          12 (  1.1%)     12 (  1.1%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```
