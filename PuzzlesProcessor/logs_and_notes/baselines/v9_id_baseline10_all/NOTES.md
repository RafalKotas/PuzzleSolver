# v9_id_baseline10_all

## Change

`processors/nonogram/logi/ocr_filename.py`: `find_character_boxes` drops boxes whose bottom
lies more than MAX_BOTTOM_DROP = 10 px below the median bottom of all boxes (only with ≥ 3
boxes) – all ID characters stand on one baseline. The rule works on character boxes, not on
the ID area, so junk touching a digit's piece of the area does not take the digit with it.

## Why

In v8 some IDs had junk next to the last digit, too close for the 120 px clustering, read as
an extra character (wrong length): logiMix 2024/08/28 – a vertical bar ~65 px lower than the
digits, logiMix 2025/10/21 – a slash ~14 px lower. Real ID characters differ in their bottom
by ≤ 1 px (checked on clean scans); 30 px (first idea) would not catch the slash, 10 px leaves
~9 px margin.

## Conclusions

- Filename errors on the whole set: 37 → 35 (3.4% → 3.2%), 2 fixed, 0 broken;
  wrong length 25 → 24, wrong characters 12 → 11.
- The baseline rule did not drop any real character (0 broken).
- Other features unchanged (only the character boxes of the ID changed).
- A puzzle can be fixed in its length but still have misread digits (e.g. logiMix 2024/08/28
  also had digits read wrong) – then it only moves from "wrong length" to "wrong characters".
- History of filename errors on the whole set (1095 puzzles):
  v6 51 (4.7%) → v7 49 (4.5%) → v7b 39 (3.6%) → v8 37 (3.4%) → v9 35 (3.2%).
- Goal ≤ 2% (≤ 21 errors): 14 more to fix. Next ideas:
  - missing "o": the ID is always "o" + 5 digits – with 5 characters found, read all 5 as
    digits and prepend "o" instead of overwriting the first digit,
  - the 11 "wrong characters" and digits misread on clean crops: check the character
    templates (filename_chars) and the matching (MSE on normalized characters).
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-07, commit 222935fe, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   24  (2.19%)
  filename wrong characters :   11  (1.00%)
  filename wrong (together) :   35  (3.20%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   13  (1.19%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v8_id_cluster120_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v8_id_cluster120_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        37 (  3.4%)     35 (  3.2%)       2       0   better
difficulty       1 (