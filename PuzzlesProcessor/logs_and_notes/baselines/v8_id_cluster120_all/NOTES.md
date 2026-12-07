# v8_id_cluster120_all

## Change

`processors/nonogram/logi/sections_extraction.py`: `id_box` has a new step 3 (`id_cluster`):
the grown pieces are grouped by the distance of their centres (centre of the bounding box,
single linkage, at most ID_MAX_CHAR_DISTANCE = 120 px); the group with the most seeds is the
ID (ties: more ink), other groups are junk and are left out of the box.

## Why

In v7b some ID areas contained junk far from the ID – curves, scratches, black bars at the
bottom of the scan, blots – read as extra characters (wrong length), e.g. logi 2026/10/23,
logi 2026/10/7, logi 2026/09/9, logiMix 2025/10/57. ID characters are only ~30–40 px apart,
so 120 px keeps the whole ID together and cuts off anything farther away.

## Conclusions

- Filename errors on the whole set: 39 → 37 (3.6% → 3.4%), 3 fixed, 1 broken;
  wrong length 27 → 25, wrong characters 12 → 12.
- Broken: 1 – TODO: check it in compare_with_v7b_rotation_pad_all.txt (FILENAME: BROKEN)
  and in filename.html; possible causes: an ID character farther than 120 px from the
  others (e.g. a wide gap after the "o"), or a junk group with more seeds than the ID.
- Other features unchanged (only the ID box changed).
- Not solved by clustering: junk close to the ID, e.g. logiMix 2024/08/28 – a vertical bar
  ~50 px right of the last digit, inside the 120 px → idea: drop pieces whose shape is far
  from a character (e.g. much taller than the other characters of the ID).
- History of filename errors on the whole set (1095 puzzles):
  v6 51 (4.7%) → v7 49 (4.5%) → v7b 39 (3.6%) → v8 37 (3.4%).
- Goal ≤ 2% (≤ 21 errors): 16 more to fix. Next ideas:
  - missing "o": the ID is always "o" + 5 digits – with 5 characters found, read all 5 as
    digits and prepend "o" instead of overwriting the first digit,
  - junk close to the ID (shape rule, see above),
  - the 12 "wrong characters": misread digits on clean crops → templates / matching.
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-07, commit 0e8098fb, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   25  (2.28%)
  filename wrong characters :   12  (1.10%)
  filename wrong (together) :   37  (3.38%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   13  (1.19%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v7b_rotation_pad_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v7b_rotation_pad_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        39 (  3.6%)     37 (  3.4%)       3       1   better, but check broken
difficulty       1 (  0.1%)      1 (  0.1%)       0       0   same
height          13 (  1.2%)     13 (  1.2%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```