# v14_split_touching_all

## Change

`processors/nonogram/logi/ocr_filename.py`: new `count_characters` (number of characters in a
box by its width: CHAR_COUNT_BY_WIDTH 14–30 → 1, 59–62 → 2, 93–94 → 3, else round(width / 29))
and `split_touching` (end of `find_character_boxes`): a box with N > 1 characters is cut into
N parts of equal width, each with a tight box around its own ink.
`tools/nonogram/filename_gallery.py`: box size, x2 / x3 and the split lines.

## Why

In v13 7 filenames had touching digits read as one character (wrong length): e.g. "94" (60 px),
"778" (94 px), "484" (93 px), "85" (60 px), "38" (62 px), "66" (61 px), "34" (59 px) –
logi 2024/02/32, 2026/10/13, 2026/10/23, 2026/10/9, 2026/11/27, logiMix 2025/07/49,
logiMix 2026/08/49. A single character is 14–30 px wide. A double-width box also scaled all
other characters of the ID wrong (common size = the largest box).

## Conclusions

- Filename errors on the whole set: 24 → 18 (2.2% → 1.6%), 7 fixed, 1 broken;
  wrong length 22 → 16, wrong characters 2 → 2.
- Goal ≤ 2% reached. Equal-width splitting was enough – no need to search for the gap
  between the touching digits.
- Broken: 1 – TODO: name it (compare_with_v13_o_by_height_all.txt, FILENAME: BROKEN).
- Other features unchanged.
- Remaining 18 (looked through in filename.html):
  - 4 × no ID area found at all (blurry / unclear scan),
  - 5 × only 1 character found (blurry scan),
  - 1 × 3 characters, 3 × 4 characters (slightly blurry scans),
  - 2 × 5 characters (last character covered by noise / an overlapping element),
  - 1 × 7 characters (a 0 with a stroke sticking out),
  - 2 × last character misread: an 8 read as 0 (a vertical line stuck to its side makes
    the waist 82%; fix tried as v15 `trim_edge_lines`, not applied – a single case) and
    a thick 4 read as 5.
  Most of them are scan quality problems, not rules.
- History of filename errors on the whole set (1095 puzzles):
  v6 51 (4.7%) → v7 49 → v7b 39 → v8 37 → v9 35 → v10 37 → v11 26 → v12 26 → v13 24
  → v14 18 (1.6%).
- Filename is good enough for now. Next targets: width (16, 1.5%) and height (13, 1.2%).
- The baseline was created before the commit ("UNCOMMITTED CHANGES" below).

## Results (generated 2026-12-08, commit eee907ce, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   16  (1.46%)
  filename wrong characters :    2  (0.18%)
  filename wrong (together) :   18  (1.64%)
  difficulty wrong          :    1  (0.09%)
  height wrong              :    8  (0.73%)
  width wrong               :   10  (0.91%)
  detection errors          :    0  (0.00%)  - their missing values are counted as wrong above
```

Compared with `v13_o_by_height_all` (fixed = wrong before, right now; broken = right before, wrong now – details in compare_with_v13_o_by_height_all.txt):

```
feature        wrong before     wrong after   fixed  broken   verdict
------------------------------------------------------------------------
filename        24 (  2.2%)     18 (  1.6%)       7       1   better, but check broken
difficulty       1 (  0.1%)      1 (  0.1%)       0       0   same
height           8 (  0.7%)      8 (  0.7%)       0       0   same
width           10 (  0.9%)     10 (  0.9%)       0       0   same
```
