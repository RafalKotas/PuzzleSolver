# v1_filename_group

## Change

Filename group and rotation as in Architect:
- processors/slitherlink/logiMix/pipeline.py: `run_logi_mix_pre_pipeline(..., pad_rotation=True,
  clean_filename=True)`:
  - `clean_filename_group` removes components that are not filename characters (too low,
    off the text line) before the angle is computed and after the rotation,
  - the rotation is done on a padded canvas, so content near the scan border is not cut off.
- processors/common/logiMix/pre_pipeline.py: `clean_filename_group` also removes components with
  less ink than `FILENAME_MIN_AREA = 0.3` × median area of the group (shared with Architect).

The manual table was corrected before this run (4 rows: 2023/10/15_1, 2025/12/29_1,
2026/04/29_1, 2026/11/3 -> 2026/12/3; 2023/01/51_edited -> 51) and got a `unique` column
(N for two puzzles printed with one ID). v0_start was re-compared with the corrected table.

## Why

2026/12/24_2 failed with "Unknown C++ exception from OpenCV code". A speck under the last
digit (94 px vs 553-607 px of the characters) joined the filename group, so the angle was
taken from the "0" to the speck (~17.6 deg instead of ~0). The rotated grid was skewed,
only 15 of 176 dots were found and the grid was cut to 3x3.
The speck was only 1.5 px over the height limit of `clean_filename_group`, so the area limit
was added as a second check.

## Conclusions

Small, targeted fix: 35 of 560 puzzles (6.2%) with a wrong feature.

- 2026/12/24_2 fixed: w06329, difficulty 2, 10x15, 176 dots.
- Compared 560 instead of 558: 2023/01/51 now matches its manual row. It was a pipeline error
  in v0 too (OpenCV exception), so it adds one wrong puzzle that was already wrong.
- Filename: 15 = 14 pipeline errors + 2026/09/43_1 (0 read as 3), the only real filename error.
- Other pipeline errors unchanged (14): 7 x OpenCV exception (2023/01/51, 2023/11 10_2, 15_1,
  24_2, 38_2, 2024/01 10_2, 15_2, 2024/05/15_1), 5 x "max() arg is an empty sequence"
  (2023/10/10_1, 2024/03/24_1, 2024/04 3, 24_1, 43_1), 1 x IndexError (2024/03/51).
  So the filename group was not their cause.
- Difficulty unchanged (34; 20 without pipeline errors): noise counted as stars (93, 12, 15),
  hand-written notes around the frame counted as stars, stars missed (0 / 1 instead of 2).
- Height / width: only the pipeline errors.
- 2024/04/38_1 and 38_2 have identical detected boards, as 2026/08/43_1 and 43_2 - consistent
  with `unique = N` in the manual table (same puzzle printed twice).
- Dot counts below 176 (10x15) / 144 (11x11) / 432 (23x17) show grids with missing dots
  (hand-drawn lines touching dots, smaller dots): 2023/11/3 only 61 dots, 2023/11/10_1 50,
  2024/01/10_1 66, 2024/05/15_2 97 - the size is still right there, but the board reading
  depends on the cells built from them.

Next:
- dots: smaller dots missed (size limit 38 px) and a tilted row split in two by the 10 px
  grouping gap (2023/11/51),
- difficulty: stars only in the top-left part of the background,
- pipeline errors: find the cause of the OpenCV exception and of the empty dot list.

## Results (generated 2026-12-14, manual table 560 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   34  (  6.1%)
  filename                          :   15  (  2.7%)
  height                            :   14  (  2.5%)
  width                             :   14  (  2.5%)
  pipeline errors                   :   14  (  2.5%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   35  (  6.2%)
```