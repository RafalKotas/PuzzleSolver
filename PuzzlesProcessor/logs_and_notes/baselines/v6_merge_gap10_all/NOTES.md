# v6_merge_gap10_all

## Change

`processors/nonogram/logi/ocr_misc.py`: new MERGE_GAP = 10 – boxes at most 10 px apart
(horizontally and vertically) are merged like overlapping ones (`Box.overlaps(other, gap)`,
`merge_overlapping(..., gap)`, `find_star_boxes(..., merge_gap)`). The 170 px limit of
a merged box stays, so whole stars are never glued together.

## Why

In v5 1 of the 2 remaining difficulty errors was a star broken into pieces that do not
overlap, only lie close to each other (24×36, 31×55, 38×25 – no merge, detected 0).
Clue digits are about 40 px apart, so they are not merged with each other; two digits of
one number (e.g. "11", ~5 px apart) merge into ~29×44 – too small to be a star.

## Conclusions

- Difficulty errors on the whole set: 2 → 1 (0.18% → 0.09%), 1 fixed, 0 broken.
  The broken star is now merged from its 3 pieces; the 10 px gap did not glue clue digits
  or neighbouring stars into anything counted as a star.
- Other features unchanged (only the star merging changed).
- History of difficulty errors on the whole set (1095 puzzles):
  old code 171 (15.6%) → v1 127 (11.6%) → v2 16 (1.5%, after rescan + manual fixes)
  → v3 8 (0.7%) → v4 5 (0.46%) → v5 2 (0.18%) → v6 1 (0.09%).
- Remaining 1: logiMix 2026/01/21 (manual 2, detected 1) – a star touching a grid line,
  one component with the grid (dropped as noise > 200 px). Not fixable by size / shape
  rules; would need e.g. template matching → left for now.
- Seen on the way: in this puzzle the stars area was cut too low (5 rows of row clues
  inside) – the 🔴 left_then_high corner was found below the real corner of the grid.
  It no longer breaks difficulty, but the same error shifts the row clues area → check
  when working on height errors.
- Difficulty is done (1094 of 1095 right). Next target: filename (51 wrong, 4.7%:
  38 wrong length, 13 wrong characters) or height / width (12 / 16).
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below); the code is
  the commit "Difficulty v6: merge star pieces up to 10 px apart".

## Results (generated 2026-12-07, commit 5186a2d2, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   38  (3.47%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   51  (4.66%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   12  (1.10%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v5_star_aspect_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v5_star_aspect_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        51 (  4.7%)     51 (  4.7%)       0       0   same
difficulty       2 (  0.2%)      1 (  0.1%)       1       0   better
height          12 (  1.1%)     12 (  1.1%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```