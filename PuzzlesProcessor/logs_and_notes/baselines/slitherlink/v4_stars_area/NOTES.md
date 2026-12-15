# v4_stars_area

## Change

Difficulty stars searched only in the top-left part of the background:
- new processors/slitherlink/logiMix/ocr_stars.py: `find_stars(components, filename_components,
  frame)` = star-sized components (`filter_star_components`, unchanged) whose centre lies
  within `STAR_AREA_X = 0.3` of the frame width and `STAR_AREA_Y = 0.3` of the frame height
  from its top-left corner; returns also the rejected ones,
- pipeline.py, step 24: `find_stars(rot_components, rotated_filename_components,
  pre["white_frame_rot"])`.
The shared processors/common/logiMix/ocr_difficulty.py is not changed.

## Why

Hand-written notes around the frame have the size of a star and were counted as stars,
e.g. 2024/03/15_1 (w05787): "6" and "7" on the right of the frame -> difficulty 3 instead
of 1. The stars are always printed at the top left: on the left of the frame (10x15, 11x11)
or above it (23x17), so the rest of the background can be ignored.

## Conclusions

5 of 559 puzzles (0.9%) with a wrong feature (v3: 9, 1.6%). Only difficulty is left.

- Fixed by the star area: 2024/03/15_1 (3 -> 1), 2023/10/15_1 (2 -> 1).
- No new difficulty errors: no real star lies outside the area.
- Also fixed, but not by this change: the two dot regressions of v2 (2023/10/10_2: 2 dots
  -> 176, 10x15; 2023/10/38_1: 160 dots -> 176, height 10). The code of the dots did not
  change, so most likely these two scans were edited again after v3 (the names were
  already `_edited`).
- Left (difficulty):
  - too few stars: 2022/10/43_1 (0 instead of 2), 2025/07/43_2 (0 / 2), 2024/01/15_2 (0 / 1),
    2024/02/43_1 (1 / 2) - wrong in every version since v0, so the stars are missed by the
    size filter (weak print, star broken into pieces), not by the area,
  - too many: 2025/05/3 (2 / 1) - a second star-sized component inside the top-left area.
- 2023/01/51 is still not compared (scan 51_edited, manual row 51).

Next:
- board digits: take the whole digit, not only its part in the inner square (v5),
- the 5 difficulty errors: look at them in the gallery; merging star pieces (as Architect v5)
  if the missed stars are broken,
- manual row 2023/01/51 -> 51_edited.

## Results (generated 2026-12-15, manual table 560 rows)

Selection: all files

```
SUMMARY (wrong / compared)
  difficulty                        :    5  (  0.9%)
  filename                          :    0  (  0.0%)
  height                            :    0  (  0.0%)
  width                             :    0  (  0.0%)
  pipeline errors                   :    0  (  0.0%)  - counted as wrong everywhere
  puzzles with any feature wrong    :    5  (  0.9%)
```