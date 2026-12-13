# v2_rotation_pad

## Change

- processors/common/logiMix/common_preprocessing.py: rotate_image(img, angle, pad=False);
  with pad=True the image is first extended on every side by the largest shift of a pixel
  during the rotation (ceil(0.5 · max(h, w) · |sin(angle)|) + 2, paper = 0), so nothing
  near the border is lost; the rotated image is larger.
- processors/common/logiMix/pre_pipeline.py: run_logi_mix_pre_pipeline(..., pad_rotation=False)
  passed to rotate_image (default False: other logiMix puzzles unchanged); fixed the path of
  the step7 debug image (was written to the drive root).
- processors/architect/logiMix/pipeline.py: pad_rotation=True.

Outside the code, between v1 and v2: broken scans were renamed / rescanned
(pipeline errors 22 -> 1, 639 scans instead of 638).

## Why

About 5 puzzles had the ID area (filename) cut off: the rotation kept the image size,
so the bottom right corner (where the ID is) moved partly out of the image.
Same problem and fix as nonogram v7b_rotation_pad.

## Conclusions

Big improvement, but mostly thanks to the repaired scans, not to the rotation:
- any feature wrong: 144 -> 126 (30.3% -> 26.6%),
- difficulty 30 -> 12, height 20 -> 2, width 22 -> 4, consistency 15-17 fixed each:
  ~18 fixed in features the rotation cannot change (height, width) = the repaired scans,
  which before counted as wrong in every feature,
- filename 34 -> 14: 22 fixed, of which only a few (~4-5) come from the padded rotation
  (the cut IDs), the rest from the repaired scans,
- broken: 2 filename and 1 rows_columns_sums_consistency - to check in
  compare_with_v1_merge_digits70.txt (bigger rotated image -> other component
  sizes / positions?).

Note: Results say UNCOMMITTED CHANGES - check that only the measured change was not
committed yet.

What is left:
- clue numbers: consistency 73-88 wrong (15-19%) - missing or misread clue digits,
- height / width 2 / 4: missing cells (broken grid lines) -> v3_complete_grid,
- difficulty 12: stars in pieces (merge pieces of one star, as in nonograms),
- filename 14.

Next: v3_complete_grid (reconstruct cells hidden by broken grid lines).

```
SUMMARY (wrong / compared)
  difficulty                        :   12  (  2.5%)
  filename                          :   14  (  3.0%)
  height                            :    2  (  0.4%)
  width                             :    4  (  0.8%)
  rows_columns_sums_consistency     :   88  ( 18.6%)
  rows_sums_houses_consistency      :   81  ( 17.1%)
  columns_sums_houses_consistency   :   73  ( 15.4%)
  pipeline errors                   :    1  (  0.2%)  - counted as wrong everywhere
  puzzles with any feature wrong    :  126  ( 26.6%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 639 scans
  rows_columns_sums_consistency     :  106  ( 16.6%)
  rows_sums_houses_consistency      :   94  ( 14.7%)
  columns_sums_houses_consistency   :   86  ( 13.5%)
```

Compared with `v1_merge_digits70` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v1_merge_digits70.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                             30 (  6.3%)     12 (  2.5%)      18       0   better
filename                               34 (  7.2%)     14 (  3.0%)      22       2   better, but check broken
height                                 20 (  4.2%)      2 (  0.4%)      18       0   better
width                                  22 (  4.7%)      4 (  0.8%)      18       0   better
rows_columns_sums_consistency         103 ( 21.8%)     88 ( 18.6%)      16       1   better, but check broken
rows_sums_houses_consistency           97 ( 20.5%)     81 ( 17.1%)      16       0   better
columns_sums_houses_consistency        90 ( 19.0%)     73 ( 15.4%)      17       0   better
```
