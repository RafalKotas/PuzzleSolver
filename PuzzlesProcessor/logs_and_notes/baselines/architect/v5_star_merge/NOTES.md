# v5_star_merge

## Change

- processors/architect/logiMix/ocr_stars.py: find_stars replaces filter_star_components
  (+ split_stars_by_box) in the architect pipeline:
  - candidates: components with the centre outside the content box (v4), not filename
    characters, not specks (both sides < NOISE_MIN = 10 px), not larger than a star,
  - merge_pieces: touching / close pieces (gap <= MERGE_GAP = 10 px) merged while the
    merged box fits a star (longer side <= STAR_MAX = 210 px); the pair with the
    smallest merged box first, so a piece joins its own star, two whole stars are never
    merged,
  - is_star: merged box with the longer side in [STAR_MIN = 100, STAR_MAX = 210] px and
    shorter / longer side >= STAR_MIN_ASPECT = 0.7.
- processors/architect/logiMix/pipeline.py: difficulty = len(find_stars(...));
  filter_star_components no longer imported.
- tools/architect/collect_features.py: star size w x h shown under every star
  (CACHE_VERSION 4).
- processors/common/logiMix/ocr_difficulty.py unchanged (other logiMix puzzles).

## Why

Stars broken into 2-3 pieces by the scan (top "/\", left "<", right bottom part):
the old filter checked every component alone, so a broken star was too small and
not counted -> too low difficulty, e.g. 2023/10/48_1_edited (4 stars, 1 found),
a06720 (2 of 4), a06673 (0 of 2). Same problem and fix as nonogram v1 / v6.

## Conclusions

Difficulty solved: 9 -> 0 wrong (9 fixed, 0 broken), 0.0% on 476 compared puzzles.
Other features unchanged, as expected.
Puzzles with any feature wrong: 111 -> 110 (23.3%) - the other fixed puzzles still
have wrong clue sums.

Star limits (100-210 px, aspect 0.7, gap 10 px) were estimated, not measured: if new
scans (or bigger "6" puzzles) fail, check the w x h of the stars in the gallery.

What is left:
- clue numbers: rows = columns sums 87 wrong (18.4%), houses consistency 64 / 52 -
  missing or misread clue digits, the biggest group now,
- filename 14 (3.0%).

Next: clue digits (missing / misread).

## Results (generated 2026-12-10, commit da862b15, UNCOMMITTED CHANGES)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    0  (  0.0%)
  filename                          :   14  (  3.0%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  rows_columns_sums_consistency     :   87  ( 18.4%)
  rows_sums_houses_consistency      :   64  ( 13.5%)
  columns_sums_houses_consistency   :   52  ( 11.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :  110  ( 23.3%)

CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): 639 scans
  rows_columns_sums_consistency     :  105  ( 16.4%)
  rows_sums_houses_consistency      :   76  ( 11.9%)
  columns_sums_houses_consistency   :   65  ( 10.2%)
```

Compared with `v4_stars_outside_content` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v4_stars_outside_content.txt):

```
feature                               wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------------------------------
difficulty                              9 (  1.9%)      0 (  0.0%)       9       0   better
filename                               14 (  3.0%)     14 (  3.0%)       0       0   same
height                                  0 (  0.0%)      0 (  0.0%)       0       0   same
width                                   0 (  0.0%)      0 (  0.0%)       0       0   same
rows_columns_sums_consistency          87 ( 18.4%)     87 ( 18.4%)       0       0   same
rows_sums_houses_consistency           64 ( 13.5%)     64 ( 13.5%)       0       0   same
columns_sums_houses_consistency        52 ( 11.0%)     52 ( 11.0%)       0       0   same
```
