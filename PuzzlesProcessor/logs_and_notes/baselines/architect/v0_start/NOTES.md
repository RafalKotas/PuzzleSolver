# v0_start

## Change

Starting point, no change in the recognition. Code as it was taken over:
- processors/architect/logiMix pipeline (filename, stars, clue digits, cells, houses),
- ocr_board.py: merged cells (broken grid line) split into k equal cells,
- pipeline.py: "review" key in the result for the review tools.

## Why

First measurement of the Architect recognition against architect_manual_features.csv
(manual values up to 2026/02), as the reference for the next versions.

## Conclusions

Overall: 163 of 476 compared puzzles (34.2%) have at least one feature wrong.
The weakest part are the clue numbers: the consistency checks fail in ~24-27%,
while difficulty, filename and size are wrong in 5-8%.

Main error groups:
1. Pipeline errors (22, 4.6%) - about 16 scans do not load at all (wrong file
   names or damaged scans). They count as wrong in every feature, so they inflate
   all the numbers. Fix: rename the files / rescan them (not a code change).
2. Difficulty (33, 6.9%) - stars broken into pieces are not recognised as stars
   (e.g. logiMix 2023/10/48_1_edited: 4 stars, only the last one found ->
   difficulty 1). Fix as for nonograms: merge pieces of one star before the size
   filter.
3. Filename (37, 7.8%) - about 5 puzzles have the ID area cut off, most likely
   by the rotation (content at the image border lost, as in nonograms before
   v7b). Fix: pad the image before rotating.
4. Clue numbers (consistency 112-128 wrong) - some clues above the columns /
   next to the rows are not detected at all or are misread (e.g. 6 read as 0
   in 2023/10/48_1_edited). Two-digit clues (10, 11, ...) are read as two
   separate clues, which also breaks height / width checks of the clues on big
   boards (56, 34x24).

Next steps (one change per version):
- v1: merge digits of two-digit clues (centre distance <= 70 px),
- then: stars merging, padded rotation, missing / misread clue digits,
- fix or rescan the ~16 broken scans (outside the code versions).

## Results (generated 2026-12-09, commit 68db1a5a, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :   33  (  6.9%)
  filename                          :   37  (  7.8%)
  height                            :   25  (  5.3%)
  width                             :   25  (  5.3%)
  rows_columns_sums_consistency     :  128  ( 26.9%)
  rows_sums_houses_consistency      :  112  ( 23.5%)
  columns_sums_houses_consistency   :  113  ( 23.7%)
  pipeline errors                   :   22  (  4.6%)  - counted as wrong everywhere
  puzzles with any feature wrong    :  163  ( 34.2%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 638 scans
  rows_columns_sums_consistency     :  148  ( 23.2%)
  rows_sums_houses_consistency      :  126  ( 19.7%)
  columns_sums_houses_consistency   :  131  ( 20.5%)
```
