# v0_start

## Change

Starting point: the existing Piramids logiMix pipeline, measured for the first time.
- tools/piramids/collect_features.py and compare_features.py (as in tools/architect and
  tools/slitherlink), pipeline.py returns a `review` key (not written to the JSON),
  puzzle.py runs the handler without debug images.
- processors/common/logiMix/common_preprocessing.py: `find_small_black_background_pixels`
  takes the flood fill seed only on paper (0) and requires the fill to cover at least
  `BACKGROUND_MIN_SHARE = 0.2` of the image; otherwise the next seed is tried (further right
  along the same row every 10 px, then the image corners). Shared with all logiMix puzzles.

So v0 is not the pure original code: without the seed fix the run crashed on scans like
2022/09/50_2, so measuring without it made no sense.

Manual table: logs_and_notes/piramids_manual_features.csv (858 rows; difficulty, filename,
height, width, unique). The clues around the grid are written to the detected CSV, but not
compared yet.

## Why

2022/09/50_2 crashed with "max() arg is an empty sequence" in `find_filename_group`.
The flood fill of the paper started 2 px right of the grid bbox at half its height. The grid is
tilted, so that point lay on the right clue "3": only the digit was filled, no background
components were found and the filename group list was empty.
After the fix: background 74% of the image, 24 components, filename group of 6 (p05082).

## Conclusions

39 of 858 puzzles (4.5%) with a wrong feature. The size is almost always right; the errors are
difficulty (stars) and the filename OCR.

- Difficulty 32 (3.7%):
  - 24 x manual 2 -> detected 1. Almost all are 23_1 or 23_3 (in 2022/08, 2022/11, 2022/12,
    2023/10, 2024/02, 2024/03, 2024/06, 2025/01, 2025/06, 2025/10, 2026/03, ...), plus 36_1 / 36_2
    in 2024/01, 2024/02, 2025/09. The same positions on the page in many months, so most likely
    one star always merges with something or is cut the same way - to check in the review images.
  - 6 x detected 0 (2023/11 17_1, 23_1, 36_1; 2024/01 23_3, 58_1; 2025/09/8_2) - no star found.
  - 2026/01/50_1: pipeline error, 2026/01/50_2: see below.
- Filename 9 (1.0%): 8->0 x4 (2022/08/17_4, 2023/10/17_4, 2024/03/17_4, 2026/01/50_2),
  6->5 x3, 0->3 x2, 9->3, 5->2. The nonogram filename OCR solved 8 / 0 / 6 / 9 by counting
  holes - a candidate for reuse here.
  - 2026/01/50_2 (p05003 instead of p06083, difficulty 0) and 2026/11/31_2 (p35333 instead of
    p06330) have 2-3 wrong characters each - probably a scan / binarization problem, not single
    confusions.
  - A wrong filename often equals the filename of another puzzle (2022/08/17_4 = 2022/07/58_2
    p05040, 2023/11/23_4 = 2023/11/17_2 p05403, 2024/01/45_2 = 2024/01/23_4 p05459,
    2026/03/31_2 = 2026/02/17_4 p06122). A duplicate check on the detected table would find
    them without the manual table.
- Height / width: only 2026/01/50_1 (IndexError: list index out of range; probably
  `assign_digits_to_grid`, `rows[0][col]`). Clean scan, 7x7, blurred lines in the bottom-left
  part - to debug step by step.
- Grid cells: 3 puzzles with missing cells, but the right size: 2022/12/17_3 (23 of 25),
  2024/01/8_2 (14 of 16), 2025/12/36_2 (34 of 36). The width is taken from the first row only.
- Clues (not compared yet): no "7" is ever detected in a 7x7 grid, but "8" 63 times in 55
  puzzles (a clue cannot be larger than the grid size) - almost certainly 7 read as 8.
  One "5" in a 4x4 grid (2026/11/8_2).
- Data:
  - 2026/05/23_1 and 23_4 have identical clues and the same filename p06196 - 23_1.png is
    most likely a copy of 23_4.png (the manual row for 23_1 also says p06196; the right ID is
    probably p06193).
  - "2022/09/50_2 — kopia.png" in the data folder (OpenCV could not read it: non-ASCII name) -
    to delete.

Next:
- v1: rotation angle from the grid edges (`angle_source="grid"`), the filename angle as fallback,
- 2026/01/50_1 pipeline error,
- difficulty: why the 23_1 / 23_3 stars lose one star,
- filename OCR: holes for 8 / 0 / 6 / 9,
- later: compare the clues (7 read as 8).

## Results (generated 2026-12-16, manual table 858 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   32  (  3.7%)
  filename                          :    9  (  1.0%)
  height                            :    1  (  0.1%)
  width                             :    1  (  0.1%)
  pipeline errors                   :    1  (  0.1%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   39  (  4.5%)
```
