# v10_digit_holes_all

## Change

`processors/nonogram/logi/ocr_filename.py`: new `explain_characters` / `classify_by_holes` /
`find_holes`: characters 2–6 are first classified by their holes – 2 holes: 8 if the middle
band (35–65%) is one piece and pinched (waist < 82% of the width), else 0; 1 hole: tall
(≥ 55%) = 0, ≥ 30% ink in the hole's box = 4, hole in the upper half = 9, lower = 6. Without
a hole: template matching against 1, 2, 3, 5, 7 only; templates never give "o" after the 1st
character. `tools/nonogram/filename_gallery.py`: shows the method (rule / tmpl) and reason.

## Why

In v9, 0 was often read as 6 (e.g. logi 2023/11/21, 2023/11/23, 2024/02/14, 2025/11/9,
logiMix 2022/11/14): pixel-by-pixel MSE with one template per digit is decided by print
thickness – the templates come from different scans (stroke 5.7–9.6 px). Holes do not depend
on thickness. First idea (vertical symmetry ≥ 80% for 0/8) did not work on the templates:
0 has only 62% (less than 6 and 9) – replaced by the hole height (0: 76%, 4/6/9: 36–41%).

## Conclusions

- Filename errors on the whole set: 35 → 37 (3.2% → 3.4%) – WORSE overall:
  11 fixed, 13 broken; wrong length 24 → 24, wrong characters 11 → 13.
- Fixed: mostly 0 read as 6 – the hole rule for 0 (tall hole) works.
- Broken: mostly 4 read as 6 or 9 (seen in filename.html, method "rule"): with a thin print
  the triangle hole of 4 has little ink in its box (thin template 4: 16% < 30%), so the 4
  rule did not fire and the hole position decided 6 / 9.
  → v11: 4 = a stem / crossbar line through ≥ 95% of the height / width + an empty
  bottom-left corner (independent of the print thickness).
- Other features unchanged.
- Seen on the way: touching digits merged into one character box (e.g. "778" in o14778)
  → idea: split boxes much wider than a typical character into equal parts.
- Lesson: rules must be checked on thin AND thick versions of the digits – the 4 rule was
  tuned on one template only.
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-07, commit 97f32093, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   24  (2.19%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   37  (3.38%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   13  (1.19%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v9_id_baseline10_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v9_id_baseline10_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        35 (  3.2%)     37 (  3.4%)      11      13   WORSE
difficulty       1 (  0.1%)      1 (  0.1%)       0       0   same
height          13 (