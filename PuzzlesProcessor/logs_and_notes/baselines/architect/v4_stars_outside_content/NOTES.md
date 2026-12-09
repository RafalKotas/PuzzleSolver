# v4_stars_outside_content

## Change

- processors/architect/logiMix/ocr_stars.py (new):
  - content_box: box (x0, y0, x1, y1) around the puzzle content - the grid (largest
    component), the clue digits above / left of it (only those at most CLUE_MAX_GAP =
    100 px from the grid, so a piece of a star that passed the digit size filter does
    not extend the box) and the filename characters,
  - split_stars_by_box: star candidates whose bbox centre lies inside the box are
    rejected.
- processors/architect/logiMix/pipeline.py: step 15 - difficulty = number of stars
  outside the content box; review data with the box and the rejected candidates.
- tools/architect/collect_features.py: the box drawn thin yellow, rejected candidates
  grey crossed (CACHE_VERSION 3).
- processors/common/logiMix/ocr_difficulty.py (filter_star_components) unchanged,
  other logiMix puzzles not affected.

## Why

filter_star_components accepts any large enough component outside the filename, so
something between the clues or in the grid could be counted as a star (too high
difficulty), e.g. a candidate among the clue digits (6th column / 10th row) in a06664.
The stars are always outside the grid, the clues and the ID.

## Conclusions

It works, nothing broken:
- difficulty 11 -> 9 (2 fixed, 0 broken),
- all other features unchanged, as expected (only the difficulty depends on the stars),
- puzzles with any feature wrong unchanged (111, 23.5%): both fixed puzzles still
  have another wrong feature (clue sums).

What is left in the difficulty (9): mostly too LOW difficulty - stars broken into
pieces are too small for the size filter (e.g. 2023/10/48_1_edited: 4 stars, 1 found).

Next:
- stars: merge pieces of one star before the size filter (as nonogram v1/v6),
- clue digits: rows = columns sums 87 wrong (18.4%) - the biggest group,
- filename 14.

## Results (generated 2026-12-10, commit 3f5be802, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    9  (  1.9%)
  filename                          :   14  (  3.0%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   87  ( 18.4%)
  rows_sums_houses_consistency      :   64  ( 13.5%)
  columns_sums_houses_consistency   :   52  ( 11.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :  111  ( 23.5%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 639 scans
  rows_columns_sums_consistency     :  105  ( 16.4%)
  rows_sums_houses_consistency      :   76  ( 11.9%)
  columns_sums_houses_consistency   :   65  ( 10.2%)
```

Compared with `v3_complete_grid` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v3_complete_grid.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                             11 (  2.3%)      9 (  1.9%)       2       0   better
filename                               14 (  3.0%)     14 (  3.0%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          87 ( 18.4%)     87 ( 18.4%)       0       0   same
rows_sums_houses_consistency           64 ( 13.5%)     64 ( 13.5%)       0       0   same
columns_sums_houses_consistency        52 ( 11.0%)     52 ( 11.0%)       0       0   same
```
