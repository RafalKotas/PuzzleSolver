## Change

`processors/nonogram/logi/ocr_misc.py`: new `is_star` – besides the size (80–170 px), a star
must be almost square: shorter side / longer side >= STAR_MIN_ASPECT = 0.77.
`tools/nonogram/difficulty_gallery.py`: legend mentions the shape rule.

## Why

In v4 3 of the 5 remaining difficulty errors were star-sized things that are not stars:
hand-drawn digits in the stars area (logiMix 2023/11/21: "2" 82×126, ratio 0.65;
logiMix 2023/11/28: "3" 100×143, 0.70) and a clue "1" merged with a broken grid line
(121×166, 0.73). Real stars have 0.87–0.92 (110×97, 153×134, 159×139), stars merged from
pieces about 0.80. 0.77 lies between the groups; 0.85 (first idea) would leave only
0.02 margin for the widest logiMix stars (159×139 = 0.874) and could reject merged stars.

## Conclusions

- Difficulty errors on the whole set: 5 → 2 (0.46% → 0.18%), 3 fixed, 0 broken.
  Both hand-drawn digits (logiMix 2023/11/21, 2023/11/28) and the clue "1" merged with
  a broken grid line are no longer counted as stars; no real star was rejected by the
  shape rule (threshold 0.77, not 0.85 – the margin for merged / wide logiMix stars held).
- Other features unchanged (only the star rule changed).
- History of difficulty errors on the whole set (1095 puzzles):
  old code 171 (15.6%) → v1 127 (11.6%) → v2 16 (1.5%, after rescan + manual fixes)
  → v3 8 (0.7%) → v4 5 (0.46%) → v5 2 (0.18%).
- Remaining 2 (pairs in difficulty.html: 2 → 1 and 2 → 0):
  - 2 → 1: logiMix 2026/01/21 – a star touching a grid line, one component with the grid,
    cannot be separated by size / shape → left for now (template matching some day),
  - 2 → 0: star pieces that do not overlap, only lie close to each other → possible v6:
    merge pieces with a few px tolerance (careful not to glue clue digits, ~25×46).
- Difficulty is done for now (0.18%, 1093 of 1095 right). Next target: filename
  (51 wrong, 4.7%: 38 wrong length, 13 wrong characters) or height / width (12 / 16).

## Results (generated 2026-12-07, commit 1a21d89a, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   38  (3.47%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   51  (4.66%)
  difficulty wrong          :    2  (0.18%)
  height wrong              :   12  (1.10%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v4_stars_above_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v4_stars_above_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        51 (  4.7%)     51 (  4.7%)       0       0   same
difficulty       5 (  0.5%)      2 (  0.2%)       3       0   better
height          12 (  1.1%)     12 (  1.1%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```
