# v2_dots

## Change

Grid dot detection and grouping (processors/slitherlink/logiMix/ocr_dots.py, pipeline.py):
- `find_grid_dots`: dot size `DOT_MIN_SIZE = 33` .. `DOT_MAX_SIZE = 50` px (was 38..50)
  and a shape check `DOT_MIN_RATIO = 0.8 <= w / h <= DOT_MAX_RATIO = 1.25`,
- rows / columns: `group_y_into_rows` / `group_x_into_columns` get
  `max_gap = LINE_GAP_PART (0.5) x dot pitch` (`line_max_gap`, `dot_pitch` = median distance
  between neighbouring dots) instead of a fixed 10 px.

Note: this run already included some of the hand-edited scans (at least 2023/01/51 was
renamed to 51_edited; noise "stars" of 2023/11 3, 24_1, 29_1 disappeared, which the dot
change cannot do). So the result is the dot change + those scan edits together.

## Why

2023/11/51 (debug run): 45 dots were missed - they have the same ink as the others but are
36-37 px high (39-40 wide), just under the 38 px limit. A row whose middle dots were missing
was then split in two: the row is tilted (~0.4 deg), its left dots have y 1581-1583, the right
ones 1567-1570, and without the middle dots the gap 1570 -> 1581 = 11 px > 10 px.
Grouping by half of the dot pitch (~80 px) keeps a tilted row together whatever is missing.

## Conclusions

Big step: 26 of 559 puzzles (4.7%) with a wrong feature (v1: 35 of 560, 6.2%).

- Pipeline errors 14 -> 5: all 7 "Unknown C++ exception from OpenCV code" are gone
  (2023/11 10_2, 15_1, 24_2, 38_2, 2024/01 10_2, 15_2, 2024/05/15_1) and 2023/10/10_1
  ("max() arg is an empty sequence") now runs (176 dots). With too few dots the grid
  degenerated into empty cells and the crop failed; with the lower size limit enough dots
  are found. Some dot counts are still low (2023/11/15_1: 51, 2024/05/15_1: 66) but the
  size is right.
- Left: 4 x "max() arg is an empty sequence" (2024/03/24_1, 2024/04 3, 24_1, 43_1) and
  IndexError (2024/03/51) - no dots found at all, a different cause.
- Filename 15 -> 6: 5 pipeline errors + 2026/09/43_1 (0 read as 3).
- Difficulty 34 -> 23: the fixed pipeline errors and the edited scans (93 / 12 / 15 stars of
  2023/11 3, 24_1, 29_1 are now right). 2024/01/15_2 runs now but has 0 stars instead of 1.
  The rest: stars missed (0 / 1 instead of 2, 43_x and 51 of several issues) and too many
  (2024/03/15_1, 2024/05/3, 2024/05/43_1, 2025/05/3, 2025/09/51 - hand-written notes).
- New errors (regressions), both on scans with hand-written marks:
  - 2023/10/10_2_edited: only 2 dots -> height 0, width 1 (v1: 176 dots, 10x15),
  - 2023/10/38_1_edited: the first row of dots dropped -> height 9 (v1: 10). Most likely
    a piece of an X mark (now within 33-50 px) became the "first row" in
    `filter_groups_by_dy`, the real row 1 was removed as too close to it, and the false
    row was removed later by `filter_groups_by_dx_ratio` (groups with <= 1 dot).
- 2023/01/51 not compared: the scan is now 51_edited, the manual row is 51.

Next:
- difficulty: stars only in the top-left part of the background,
- the two regressions: in `clean_grid_dots` keep the group with more dots instead of
  the first one when two groups are too close,
- the 5 scans without any dots,
- the manual row 2023/01/51 -> 51_edited.

## Results (generated 2026-12-14, manual table 560 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   23  (  4.1%)
  filename                          :    6  (  1.1%)
  height                            :    7  (  1.3%)
  width                             :    6  (  1.1%)
  pipeline errors                   :    5  (  0.9%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   26  (  4.7%)
```