# v7b_rotation_pad_all

## Change

- `processors/nonogram/logi/preprocessing.py`: `rotate_image` pads the image with white on
  every side before rotating (by as much as the rotation can move a pixel near the border,
  + 2 px), rotates around the centre of the padded image and keeps its full size;
  BORDER_CONSTANT (white) instead of BORDER_REPLICATE.
- `processors/nonogram/logi/sections_extraction.py`: `grow_id_area(..., return_added=True)`
  also returns the mask of pixels added by the growth.
- `tools/nonogram/review_gallery.py`: saves that mask (crops/<tag>_id_added.png,
  CACHE_VERSION 3); `tools/nonogram/filename_gallery.py`: draws the added pixels blue.

## Why

In v7 the filename gallery showed IDs cut at the BOTTOM by a straight line and a missing "o"
(e.g. logi 2025/10/3_2 "o13531", logi 2025/12/18_19 "o14307" – 5 characters found, the first
digit overwritten by the hard-coded "o"). The deskew rotation kept the image size, so content
near the bottom edge of the scan was rotated out of the image and lost (reproduced: ID height
41 → 30 px or not found at all after a −0.6° rotation of a scan cut just below the ID).

## Conclusions

- Filename errors on the whole set: v6 51 (4.7%) → v7 49 → v7b 39 (3.6%);
  against v6: 13 fixed, 1 broken. Wrong length 38 → 27, wrong characters 13 → 12.
  Most of the gain comes from the padding, not from growing (v7 alone fixed 2).
- Side effect: height 12 → 13 (0 fixed, 1 broken) – the rotation changes the whole image,
  so one puzzle's rows are now counted differently.
  TODO: check the broken ones in compare_with_v6_merge_gap10_all.txt
  (FILENAME: BROKEN and HEIGHT: BROKEN) – are they the same puzzle? why?
- Difficulty and width unchanged.
- Goal for filename: ≤ 2% (≤ 21 errors) – 18 more to fix.
  Next ideas:
  - missing "o": the ID is always "o" + 5 digits – with 5 characters found, read all 5 as
    digits and prepend "o" instead of overwriting the first digit,
  - look at the remaining 27 "wrong length" in filename.html (blue = grown pixels).
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-07, commit cadc84f7, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   27  (2.47%)
  filename wrong characters :   12  (1.10%)
  filename wrong (together) :   39  (3.56%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   13  (1.19%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v6_merge_gap10_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v6_merge_gap10_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        51 (  4.7%)     39 (  3.6%)      13       1   better
difficulty       1 (  0.1%)      1 (  0.1%)       0       0   same
height          12 (  1.1%)     12 (  1.1%)       0       1   WORSE
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```