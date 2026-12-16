# v3_stars

## Change

New star detection (processors/piramids/logiMix/ocr_stars.py, `find_stars`), replacing
`filter_star_components_unified` (ocr_difficulty.py is no longer used by Piramids):
1. Star area: only background components with the centre between the top left corner of the
   image and the top left corner of the grid (`star_area`: (0, 0) -> (frame x_min, y_min)).
   Clue digits, the filename and the grid lie outside it.
2. Broken stars: touching pieces (boxes <= MERGE_GAP = 5 px apart) are merged while the merged
   box stays <= STAR_MAX = 200 px (`merge_pieces`, as in architect ocr_stars v5); the pair with
   the smallest merged box first, so a piece joins its own star.
3. A star: longer side 80-200 px, shorter / longer >= 0.6 (generous - only the star area is
   searched). Specks with the longer side < 10 px are dropped.
- pipeline.py: `find_stars`; `review` has `star_area`.
- collect_features.py: the star area drawn orange; CACHE_VERSION 3.

## Why

All 31 difficulty errors of v2 were stars (24 x 2 -> 1, 7 x -> 0), most on 23_1 / 23_3.
On these scans one star (or both) is broken into separate strokes (e.g. 2023/11/17_1: three
strokes, each smaller than a star), so the size filter dropped them.
Whole stars are ~146 x 129 px and only ~10 px apart, so the merge gap must be smaller than
10 px; the pieces of one star overlap once the boxes of its first pieces are joined.
Checked: 2026/01/50_1 and 2022/09/50_2 -> 2 stars of 1 piece each; a star broken into
3 pieces next to a second one 10 px away -> 2 stars of 3 pieces each.

## Conclusions

12 of 858 (1.4%), was 40 (4.7%) in v2.

- Difficulty 2 (was 31): 29 puzzles fixed, no regressions (only the difficulty column
  changed against v2; everything else identical).
- Still wrong: 2023/11/23_1 and 2024/01/23_3 - 2 stars, 1 detected (was 0 in v2: one star is
  merged now, the other is still missing - to look at in the review images; probably pieces
  > 5 px apart or a piece outside the star area).
- Filename 10 - unchanged, the character OCR (8->0 x3, 6->5 x3, 5->2 x2, 0->3 x2, 8->4, 9->3,
  3->2); 2026/01/50_2 and 2026/11/31_2 with several wrong characters.

Next:
- the 2 remaining stars,
- filename OCR: holes for 8 / 0 / 6 / 9 (as in the nonogram),
- later: compare the clues (7 read as 8, missing blurred digits).

## Results (generated 2026-12-16, manual table 858 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    2  (  0.2%)
  filename                          :   10  (  1.2%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :   12  (  1.4%)
```
