# v12_narrow_one_all

## Change

`processors/nonogram/logi/ocr_filename.py`, `explain_characters`: a character without holes
narrower than ONE_MAX_WIDTH = 20 px (width of its own box, before scaling) is 1; wider ones
without holes are matched only against the templates 2, 3, 5, 7 (NO_HOLE_DIGITS).

## Why

The 1 is much narrower than other digits (16–17 px vs 28–30 px, height 40–43 px). In template
matching every character is stretched to a common size, so a stretched 1 could be confused
with other digits; its width decides it without templates.

## Conclusions

- No change on the whole set: filename 26 → 26, 0 fixed, 0 broken.
  In v11 the 1s were already read right by the templates (limited to 1, 2, 3, 5, 7 for
  characters without holes), so this rule only makes it independent of the templates –
  safer for other scans, and 1 no longer competes with 2, 3, 5, 7 in MSE.
- The wrong characters (2) and wrong length (24) are not about the 1 itself. Seen in the
  gallery: a 1 lost because it was the 1st box and was overwritten by the hard-coded "o"
  (logi o10304 → "o0304"): the real "o" (29 px high) was not a seed in id_box (min 30 px)
  → v13: seeds from 20 px, "o" recognized by its height, added if missing.
- Other features unchanged.
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-07, commit e9c9dcfd, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   24  (2.19%)
  filename wrong characters :    2  (0.18%)
  filename wrong (together) :   26  (2.37%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   13  (1.19%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v11_four_line_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v11_four_line_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        26 (  2.4%)     26 (  2.4%)       0       0   same
difficulty       1 (  0.1%)      1 (  0.1%)       0       0   same
height          13 (  1.2%)     13 (  1.2%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```