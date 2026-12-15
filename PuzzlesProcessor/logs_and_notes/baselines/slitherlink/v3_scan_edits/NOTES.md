# v3_scan_edits

## Change

No code change. Scans with problems were edited by hand (closed frames, so the background is
found as a whole; redrawn unreadable stars; cleaned noise and hand-written marks).
Edited files get the suffix `_edited`; the manual table was updated with the new names.

Some edits were already in v2_dots (see its NOTES); it is not recorded which file was edited
when. Compared with the v2 detected CSV:
- renamed to `_edited` since v2 (11): 2024/03/51, 2025/09/51, 2025/10/51, 2025/11/43_2,
  2026/02 43_1, 43_2, 51, 2026/03/43_1, 2026/09 10_1, 43_1, 2026/11/51,
- already `_edited` but with a different result than in v2 (6): 2024/03/24_1,
  2024/04 3, 24_1, 43_1, 2024/05 3, 43_1.

## Why

The remaining errors of v2 were mostly scans where a code fix would be a fix for one scan:
an open frame (the background flood fill leaks inside, no grid dots are found), stars printed
too weakly to be one component, a blurred filename digit. Editing these few scans is cheaper
and keeps the code simple; the edits are kept as separate `_edited` files.

## Conclusions

9 of 559 puzzles (1.6%) with a wrong feature (v2: 26, 4.7%).

- Pipeline errors 5 -> 0: the 4 "max() arg is an empty sequence" (2024/03/24_1, 2024/04 3,
  24_1, 43_1) and the IndexError (2024/03/51) were open frames - all run now.
- Filename 6 -> 0: 5 pipeline errors + 2026/09/43_1 (0 read as 3), fixed by the edit.
- Difficulty 23 -> 7. Left:
  - too few stars: 2022/10/43_1 (0 instead of 2), 2024/01/15_2 (0 / 1), 2024/02/43_1 (1 / 2),
    2025/07/43_2 (0 / 2) - stars missed or broken into pieces,
  - too many: 2023/10/15_1 (2 / 1), 2024/03/15_1 (3 / 1, hand-written "6" and "7" right of
    the frame), 2025/05/3 (2 / 1).
- Height / width: only the two v2 regressions (2023/10/10_2: 2 dots -> 0x1; 2023/10/38_1:
  first row of dots dropped -> height 9).
- 2023/01/51 is still not compared: the scan is 51_edited, the manual row is 51.

Next:
- difficulty: stars only in the top-left part of the background (2024/03/15_1),
- the two dot regressions (`clean_grid_dots`),
- board digits: take the whole digit, not only its part in the inner square (3 read as 2),
- manual row 2023/01/51 -> 51_edited.

## Results (generated 2026-12-15, manual table 560 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    7  (  1.3%)
  filename                          :    0  (  0.0%)
  height                            :    2  (  0.4%)
  width                             :    1  (  0.2%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :    9  (  1.6%)
```