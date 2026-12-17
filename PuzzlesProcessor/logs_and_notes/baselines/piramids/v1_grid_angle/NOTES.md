# v1_grid_angle

## Change

Rotation angle from the outer edges of the grid instead of the filename:
- processors/common/logiMix/common_preprocessing.py: `edge_profiles`, `fit_edge_line`,
  `compute_angle_from_grid_edges`. For the largest component (the grid) the first / last ink
  pixel of every column (top / bottom edge) and row (left / right edge) is taken, 15% of each
  profile is cut at both ends (corners), a robust line is fitted (median slope of point pairs
  half the profile apart), points farther than 3 px are dropped and the line is fitted again.
  An edge counts if >= 50% of its points lie on the line; the angle is the median of the edges.
  None (-> filename angle) if < 2 edges, the edges differ by > 1 deg or the angle is > 20 deg.
- processors/common/logiMix/pre_pipeline.py: `angle_source="filename" | "grid"` (default
  "filename", other puzzles unchanged); with "grid" the filename angle is computed only as a
  fallback. Debug image step8_grid_edges.png; result keys `angle`, `angle_source`.
- processors/piramids/logiMix/pipeline.py: `angle_source="grid"`.

"2022/09/50_2 — kopia.png" was removed from the data folder (859 -> 858 detected rows).

## Why

The filename angle is measured on 6 small characters (~170 px), so an error of ~1 deg is easy;
on a grid of ~1350 px that is ~24 px between its ends. The grid edges are 8x longer.
Checked by hand: 2022/09/50_2 filename 11.13 deg, edges 10.75 / 10.73 / 10.97 / 10.98 -> 10.86;
2026/01/50_1 filename -0.47, edges -> -0.49; after the rotation both grids at 0.00 deg.
The gap in the bottom border of 2026/01/50_1 does not matter (732 of ~1010 points still fit).

## Conclusions

Worse: 42 of 858 (4.9%) instead of 39 (4.5%). The angle changed only by tenths of a degree,
but the filename OCR and one grid reacted to it.

- Filename 12 (was 9): 2 fixed (2024/03/17_4 p05548, 2026/03/31_2 p06152), 4 broken
  (2023/01/50_2 8->4, 2023/10/50_2 5->2, 2024/03/58_2 5->2, 2026/02/50_1 3->2). The character
  OCR (`classify_digit_by_stats`) flips on a rotation difference of ~0.3 deg - the OCR is the
  weak point, not the angle. Possible contribution: the horizontal and vertical edges differ
  by ~0.2 deg (slightly sheared scans) and the median mixes them, while the filename is
  aligned with the horizontal ones.
- New pipeline error 2026/10/17_4 (IndexError, the same `rows[...][col]` crash as
  2026/01/50_1): 5x5 grid that was read correctly in v0 - to debug; most likely a row split /
  missing cells after the rotation.
- Difficulty: only the new pipeline error (+1); the stars are unchanged.
- Clues (not compared): 2 more 6 -> 8 (2022/07/45_2 right, 2025/07/45_1 bottom).
- Everything else identical to v0.

Next:
- v2: complete the grid from the detected cells (N x N from the cell pitch) - should remove
  both IndexErrors (2026/01/50_1, 2026/10/17_4),
- filename OCR: holes for 8 / 0 / 6 / 9 (as in the nonogram), so it does not depend on
  tenths of a degree,
- possibly: angle from the horizontal edges only (top / bottom).

## Results (generated 2026-12-16, manual table 858 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   33  (  3.8%)
  filename                          :   12  (  1.4%)
  height                            :    2  (  0.2%)
  width                             :    2  (  0.2%)
  pipeline errors                   :    2  (  0.2%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   42  (  4.9%)
```
