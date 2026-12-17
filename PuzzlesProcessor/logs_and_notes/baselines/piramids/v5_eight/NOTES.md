# v5_eight

## Change

Filename OCR: a digit with the two loops of an 8 is no longer read as a 4.
- processors/common/ocr_digits_common.py:
  - `EIGHT_MIN_HOLE_SHARE = 0.08`,
  - `has_two_big_holes(img)`: at least two inner holes (`get_inner_black_components`), each
    with an area of at least 8 % of the digit box (w x h, the digit with its background),
  - `four_rule` parameter in `classify_digit_by_stats` and `recognize_filename_digits`:
    "columns" (old rule, default - other puzzles unchanged): >= 3 full-height ink columns in
    the right half -> 4; "columns_not_8": the same, unless `has_two_big_holes` - such a digit
    goes on to the holes test, where two holes give 8.
- processors/piramids/logiMix/pipeline.py: `recognize_filename_digits(..., "p",
  two_rule="diagonal", four_rule="columns_not_8")`.

## Why

2023/01/50_2 p05178 was read as p05174: the 8 has a straight right side, so 3 columns of its
right half are ink over >= 90 % of the height and the 4 rule (checked before the holes) caught
it. On the review crop scaled back to the scan size: the 8 has 3 such columns and two holes of
0.099 and 0.148 of its box; other 8s 0.12 / 0.17; a 4 has one hole 0.09-0.10; 6 / 9 one hole
~0.19-0.20; 0 one hole ~0.34-0.37. 8 % separates the loops of an 8 from everything else.
Checked on 8 filename crops (p05178, p05463, p05082, p05102, p05571, p06254, p05970, p06133):
all read correctly with two_rule="diagonal" + four_rule="columns_not_8".

## Conclusions

8 of 858 (0.9%), was 9 (1.0%) in v4 - below 1 %.

- Filename 6 (was 7): 2023/01/50_2 fixed (p05178). No regressions - this is the only value that
  changed against v4.
- Remaining filename errors:
  - 8 -> 0 x2 (2022/08/17_4, 2023/10/17_4) - probably one of the two loops lost or open
    after the binarization, so the digit has one large hole,
  - 9 -> 3 (2023/11/23_4), 6 -> 5 (2024/01/45_2) - the loop not found (open / too small),
  - 2026/01/50_2 (p05003 instead of p06083) and 2026/11/31_2 (p35333 instead of p06330):
    several characters wrong - scan / binarization problems.
- Difficulty 2 (2023/11/23_1, 2024/01/23_3) - small pieces of broken stars, left as they are.
- A 3 with 3 full columns on the right would still be a 4 (no holes); not seen in the data
  (the 3 of p05463 has 2 such columns).

Possible next steps (not required for the merge):
- 8 -> 0 / 6 -> 5 / 9 -> 3: look at the holes of these digits in the review images,
- compare the clues around the grid (7 read as 8, missing blurred digits).

## Results (generated 2026-12-17, manual table 858 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    2  (  0.2%)
  filename                          :    6  (  0.7%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :    8  (  0.9%)
```
