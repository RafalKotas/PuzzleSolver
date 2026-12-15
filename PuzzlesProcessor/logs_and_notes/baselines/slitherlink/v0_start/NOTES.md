# v0_start

## Change

Starting point, no change in the recognition. Code as it was taken over:
- processors/slitherlink/logiMix pipeline (filename, grid dots -> rows / columns -> cells,
  digits 0-3 in the cells, stars),
- pipeline.py: "review" key in the result for the review tools,
- puzzle.py: fixed handler call (3 arguments to a 2-argument function), old validation
  output removed.
New tools: tools/slitherlink/collect_features.py, compare_features.py.

## Why

First measurement of the Slitherlink recognition against slitherlink_manual_features.csv
(logiMix, 40 issues, 560 puzzles), as the reference for the next versions.
A sample of 30 puzzles (--sample 30 --seed 1) had 0 errors.

## Conclusions

Good start: 38 of 558 puzzles (6.8%) have a wrong feature.

Main error groups:
1. Pipeline errors (14, 2.5%) - counted as wrong in every feature:
   - "Unknown C++ exception from OpenCV code" (8): 2023/11 (10_2, 15_1, 24_2, 38_2),
     2024/01 (10_2, 15_2), 2024/05/15_1, 2026/12/24_2 - mostly _edited scans,
   - "max() arg is an empty sequence" (5): 2023/10/10_1, 2024/03/24_1, 2024/04
     (3, 24_1, 43_1) - most likely no grid dots found (group_dots_by_y on an empty list),
   - "list index out of range" (1): 2024/03/51.
2. Difficulty (34, 6.1%; 20 without the pipeline errors):
   - too many stars: 93, 12, 15 (2023/11 3, 24_1, 29_1) - noise taken as stars,
   - too few: 0 or 1 instead of 2 (43_x, 51 of several issues) - stars missed or
     broken into pieces,
   - too many by 1-2: 3 instead of 1 / 2 (2024/03/15_1, 2024/05/3, 2024/05/43_1).
   Same filter as Architect before v4 / v5 (no content box, no merging of pieces).
3. Filename (19, 3.4%): 14 pipeline errors; of the other 5, 4 are mistakes in the manual
   table (2023/10/15_1 -> w05675, 2025/12/29_1 -> w06125, 2026/04/29_1 -> w06209,
   duplicated row 2026/11/3 that should be 2026/12/3) - only 2026/09/43_1 (0 read as 3)
   is a real recognition error.
4. Height / width (14 each): only the pipeline errors.

Note: the report shows puzzle numbers like 431 / 291 - old norm_num in
tools/architect/compare_features.py ("43_1" read as a number); fixed in the tools package.

Next:
- fix the manual table (4 rows) and refresh the report,
- pipeline errors: find the cause of the OpenCV exception and of the empty dot list,
- difficulty: stars outside the content box + merging of star pieces (as Architect v4 / v5).

## Results (generated 2026-12-14, manual table 559 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   34  (  6.1%)
  filename                          :   19  (  3.4%)
  height                            :   14  (  2.5%)
  width                             :   14  (  2.5%)
  pipeline errors                   :   14  (  2.5%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   38  (  6.8%)
```