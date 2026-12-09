# v3_complete_grid

## Change

- processors/architect/logiMix/ocr_board.py: complete_grid(cells, region_shape) replaces
  sort_cells_into_grid:
  - pitch (distance between centres of neighbouring cells) from the detected cells,
  - least squares fit of one lattice to all cell centres
    (cx = x0 + px·c + sx·r, cy = y0 + py·r + sy·c; sx, sy = small tilt),
    cells further than 1/4 pitch from it dropped as outliers, indices recomputed, refitted,
  - number of rows / columns = size of the grid frame (region) / pitch,
  - every position without a detected cell gets a reconstructed cell ("synthetic"):
    centre from the lattice, size = median detected cell shrunk by 6% per side;
    attach_backgrounds_to_grid uses its own box as its background (house detection).
- pipeline.py: complete_grid instead of sort_cells_into_grid; review data lists the
  reconstructed cells.
- tools/architect: reconstructed cells drawn purple in the gallery, synthetic_cells column
  in the detected CSV, diagnostic note "N reconstructed cells".

Measured on 4979ba6b + these changes (code and results committed together).

## Why

Broken grid lines merge several cells into one irregular white area (a long strip or a
"staircase"); it fails the cell size filter, so the cells are missing: rows of different
length, wrong width / height, houses in those cells not found (e.g. a06556, a06721, a07120:
whole columns at the right side missing).
Generalisation of constructing the 4th corner of a cell from two of its sides with
parallel lines: the lattice uses all cells at once, so one crooked line or corner does not
shift the result, and cell centres do not depend on the grid line thickness.

## Conclusions

It works, below the 25% goal for 2026-12-09:
- any feature wrong: 126 -> 111 (26.6% -> 23.5%),
- height 2 -> 0, width 4 -> 0: the grid size is now always right,
- houses consistency: rows = houses 81 -> 64 (18 fixed), columns = houses 73 -> 52
  (22 fixed) - houses in the reconstructed cells are found,
- rows = columns sums almost unchanged (88 -> 87): it does not depend on the grid, only on
  the clue digits - expected,
- pipeline errors 1 -> 0, difficulty 1 fixed (that puzzle probably failed on the grid before),
- broken: 1 in each houses consistency - to check in compare_with_v2_rotation_pad.txt
  (a reconstructed cell off its place, or a grid line fragment taken as a house?).

What is left:
- clue numbers: rows = columns sums 87 wrong (18.4%) - the biggest group now:
  missing or misread clue digits (e.g. 6 read as 0),
- difficulty 11: stars in pieces,
- filename 14.

Next: clue digits (missing / misread), then stars merging.

## Results (generated 2026-12-09, commit 4979ba6b, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   11  (  2.3%)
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

Compared with `v2_rotation_pad` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v2_rotation_pad.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                             12 (  2.5%)     11 (  2.3%)       1       0   better
filename                               14 (  3.0%)     14 (  3.0%)       0       0   same
height                                  2 (  0.4%)      0 (  0.0%)       2       0   better
width                                   4 (  0.8%)      0 (  0.0%)       4       0   better
rows_columns_sums_consistency          88 ( 18.6%)     87 ( 18.4%)       1       0   better
rows_sums_houses_consistency           81 ( 17.1%)     64 ( 13.5%)      18       1   better, but check broken
columns_sums_houses_consistency        73 ( 15.4%)     52 ( 11.0%)      22       1   better, but check broken
```
