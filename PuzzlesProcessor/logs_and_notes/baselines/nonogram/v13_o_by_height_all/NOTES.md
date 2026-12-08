# v13_o_by_height_all

## Change

- `processors/nonogram/logi/sections_extraction.py`, `id_box`: min_height of seeds 30 → 20 px.
- `processors/nonogram/logi/ocr_filename.py`, `explain_characters`: the 1st box is "o" only if
  it is lower than O_MAX_HEIGHT = 85% of the median character height; otherwise the "o" was not
  found – all boxes are read as digits and "o" is added in front. `read_filename` uses it.
- `tools/nonogram/filename_gallery.py`: "+o" mark for an added "o", "o (NN% of the height)".

## Why

logi o10304: the "o" is only 29 px high (digits 41–42 px), so it was not a seed (min 30 px)
and was lost; the "1" was then the 1st box and was overwritten by the hard-coded "o" → "o0304".
The "o" is 69–78% of the digit height, a digit ~100% – so the height tells them apart.

## Conclusions

- Filename errors on the whole set: 26 → 24 (2.4% → 2.2%), 2 fixed, 0 broken;
  wrong length 24 → 22, wrong characters 2 → 2.
- The lower seed height (20 px) did not let junk into the ID (0 broken) – the 120 px
  clustering and the baseline rule keep it out.
- A digit can no longer be overwritten by "o": the "o" is decided by its height.
- Other features unchanged.
- History of filename errors on the whole set (1095 puzzles):
  v6 51 (4.7%) → v7 49 → v7b 39 → v8 37 → v9 35 → v10 37 → v11 26 → v12 26 → v13 24 (2.2%).
- Goal ≤ 2% (≤ 21 errors): 3 more. Remaining: wrong length 22, wrong characters 2.
  Next: touching digits merged into one box (e.g. "34", "778") → split a box much wider
  than a typical digit (median width) into N = round(width / typical width) equal parts.
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-07, commit fbeed0f5, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   22  (2.01%)
  filename wrong characters :    2  (0.18%)
  filename wrong (together) :   24  (2.19%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :   13  (1.19%)
  width wrong               :   16  (1.46%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v12_narrow_one_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v12_narrow_one_all.txt):

```
feature        wrong before     wrong after   fixed