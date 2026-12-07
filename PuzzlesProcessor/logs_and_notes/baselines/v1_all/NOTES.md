# v1_all

## Change

None in the code – the same version as `v1_star_merge` (stars: noise dropped, overlapping
pieces merged, see `v1_star_merge/NOTES.md`), run on the whole set instead of the first 200.

## Why

`v1_star_merge` was designed and checked on the first 200 puzzles only (logi 2023/10 – 2024/06).
This run checks whether the improvement holds on all logi + logiMix scans (1095), including
logi 2025–2026 and logiMix, where the stars are bigger (about 146–159 × 135–140 px).

## Conclusions

- Difficulty errors on the whole set: old code 171 (15.6%) → v1 127 (11.6%).
  Better, but far from the 0.5% seen on the first 200 – the first 200 were not representative.
- Most of the remaining errors: logiMix puzzles with detected 0 – all stars found, but
  rejected, because logiMix stars are 157–159 px wide, above STAR_MAX = 155
  (e.g. logiMix 2022/10/42, 2022/10/49, 2022/11/42, 2022/11/49) → v2: STAR_MAX 170.
- 29 detection errors = damaged scans of logi 2026/10 ("cannot read the image"); they count
  as wrong in every feature. Rescanned later (see v2_star_max170_all).
- Other features (filename, height, width) unchanged – not touched by this version.
- Lesson: check every change on the whole set, not only on the first N puzzles.
- The baseline was created with uncommitted changes in the working copy
  ("UNCOMMITTED CHANGES" above); the difficulty code is the one from v1_star_merge.

## Results (generated 2026-12-06, commit e20b8809, UNCOMMITTED CHANGES)

Selection: source=logi,logiMix

```
SUMMARY
  filename wrong length     :   59  (5.39%)
  filename wrong characters :   13  (1.19%)
  filename wrong (together) :   72  (6.58%)
  difficulty wrong          :  127  (11.60%)
  height wrong              :   41  (3.74%)
  width wrong               :   45  (4.11%)
  detection errors          :   29  (2.65%)  - their missing values are counted as wrong above
```