# v7_id_grow15_all

## Change

`processors/nonogram/logi/sections_extraction.py`: `extract_id_area` now returns the id_box
grown by ID_GROW = 15 px up and down (`grow_id_area`): rows of the grid's bottom line in the
upper extension are removed (horizontal run > 2 × character height or > 80% of the width),
then only ink connected to the characters of the original box is kept.

## Why

id_box searches only below the grid's bottom edge (per column), so characters printed close
to the grid lose their top part and are misread (e.g. o08965: the cut "8" read as "9").

## Conclusions

- Filename errors on the whole set: 51 → 49 (4.7% → 4.5%), 2 fixed, 0 broken;
  both fixed ones were in the "wrong length" group (38 → 36), wrong characters unchanged (13).
  Growing did not break anything (no dust or grid line glued to the characters).
- Other features unchanged (only the ID area changed).
- The gain is small because most cut characters were NOT cut by id_box: in the filename
  gallery (e.g. logi 2025/10/3_2 "o13531", logi 2025/12/18_19 "o14307") the digits were cut
  at the BOTTOM by a straight line and the small "o" was missing completely (5 characters,
  the first digit overwritten by the hard-coded "o"). Cause: the deskew rotation kept the
  image size, so content close to the bottom edge of the scan was rotated out of the image –
  those pixels did not exist any more, so growing could not bring them back.
  → v7b: pad the image before rotating (preprocessing.rotate_image).
- The gallery cannot show the effect of growing yet → v7b also marks the added pixels blue
  (review_gallery saves the mask, filename_gallery colours it).
- Still open: a missing "o" when it is not detected at all → idea: the ID is always
  "o" + 5 digits, so with 5 characters found, read all 5 as digits and prepend "o".
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below); the code is
  the commit "Filename v7: grow ID characters up to 15 px up/down (grid line removed first)".

## Results (generated 2026-12-07, commit 3ae9196c, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   36  (3.29%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   49  (4.47%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   12  (1.10%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v6_merge_gap10_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v6_merge_gap10_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        51 (  4.7%)     49 (  4.5%)       2       0   better
difficulty       1 (  0.1%)      1 (  0.1%)       0       0   same
height          12 (  1.1%)     12 (  1.1%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```
