# v11_four_line_all

## Change

`processors/nonogram/logi/ocr_filename.py`, `classify_by_holes`: the rule for 4 (1 hole, not
tall) is no longer "≥ 30% ink in the hole's box", but: a continuous ink line through ≥ 95% of
the height (stem) or of the width (crossbar) AND an empty bottom-left corner (below 80% of the
height, left 45% of the width: ≤ 10% ink). New helper `longest_line`.

## Why

In v10 many 4s were read as 6 or 9: with a thin print the triangle hole of 4 has little ink
around it (thin template 4: 16% < 30%). The stem / crossbar line alone also fires on thick 6 and
9 (97–100%), so the empty bottom-left corner was added (4: 0%, 6 / 9 / 0: 27–93% in all tested
thicknesses).

## Conclusions

- Filename errors on the whole set: 37 → 26 (3.4% → 2.4%), 11 fixed, 0 broken;
  wrong characters 13 → 2, wrong length 24 → 24.
- Together with v10 (0 by the hole height) the hole rules now work: against v9 (35, before the
  rules) 26 – the 4 → 6 / 9 regression of v10 is gone and the 0 → 6 fixes stay.
- Other features unchanged.
- History of filename errors on the whole set (1095 puzzles):
  v6 51 (4.7%) → v7 49 → v7b 39 → v8 37 → v9 35 → v10 37 → v11 26 (2.4%).
- Goal ≤ 2% (≤ 21 errors): 5 more. Almost all remaining errors are "wrong length" (24):
  - touching digits merged into one character box (e.g. "778" in o14778)
    → split boxes much wider than a typical character into equal parts,
  - missing "o" (5 characters found) → read all 5 as digits and prepend "o",
  - look at the rest in filename.html (group "wrong length", detail by length).
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-07, commit d5ece4b2, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   24  (2.19%)
  filename wrong characters :    2  (0.18%)
  filename wrong (together) :   26  (2.37%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   13  (1.19%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v10_digit_holes_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v10_digit_holes_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        37 (  3.4%)     26 (  2.4%)      11       0   better
difficulty       1 (  0.1%)      1 (  0.1%)       0       0   same
height          13 (  1.2%)     13 (  1.2%)       0       0   same
width           16 (  1.5%)     16 (  1.5%)       0       0   same
```