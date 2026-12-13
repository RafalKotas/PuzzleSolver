# v1_first500

## Change

None in the code – the same version as `v1_star_merge` (stars: noise dropped, overlapping
pieces merged, see `v1_star_merge/NOTES.md`), run on the first 500 puzzles instead of the
first 200.

## Why

A check on a bigger set before running on everything: does the result of `v1_star_merge`
(1 difficulty error on the first 200) hold on 500 puzzles? The first 500 in natural order
are logi only (2023/10 onwards), no logiMix.

## Conclusions

- Difficulty errors: 2 of 500 (0.4%) – only 1 more than on the first 200, so on logi
  the v1 star limits (80–155 px) work well. The problems of the rest of the set
  (logiMix stars wider than 155 px) showed up only in `v1_all`.
- New kinds of errors seen in difficulty.html:
  - stars area cut too low: it included 5 rows of row clues – the 🔴 left_then_high corner
    was found a few rows below the real corner of the grid (a grid_detection problem; the
    same error also shifts the row clues area),
  - star pieces that do not overlap, only lie close to each other (24×36, 31×55, 38×25),
    so they are not merged → idea: merging with a few px tolerance (careful not to glue
    clue digits, ~25×46, into something star-sized).
- Other features on the first 500 (for comparison with the whole set later):
  filename 18 wrong (3.6%), height 8 (1.6%), width 11 (2.2%), no detection errors.
- Next: run v1 on the whole set (`v1_all`).
- The baseline was created with uncommitted changes in the working copy
  ("UNCOMMITTED CHANGES" below); the difficulty code is the one from v1_star_merge.

## Results (generated 2026-12-06, commit e20b8809, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix, limit=500

```
SUMMARY
  filename wrong length     :   12  (2.40%)
  filename wrong characters :    6  (1.20%)
  filename wrong (together) :   18  (3.60%)
  difficulty wrong          :    2  (0.40%)
  height wrong              :    8  (1.60%)
  width wrong               :   11  (2.20%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```