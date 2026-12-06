# v1_star_merge

## Change

`processors/nonogram/logi/ocr_misc.py` – new `find_star_boxes`, used by `detect_difficulty_from_stars`:
1. components with width or height < 10 px or > 200 px are dropped as noise
   (grid lines like 142×804 or 417×1, thin lines like 1×26),
2. overlapping bounding boxes are merged (repeatedly), but only if the merged box still fits
   one star (≤ 155 px) – so neighbouring stars are never glued together,
3. a box with width and height in 80–155 px is a star.

`tools/nonogram/difficulty_gallery.py` draws the boxes of the new algorithm
(green = star, "N pcs" = merged from N pieces, red = not a star's size, grey = noise).

## Why

Most difficulty errors in v0 were broken stars: the star falls apart into 2–3 components,
none of them has a star's size, but their boxes overlap
(2023/10/3_1: 79×95 + 58×61, 2023/10/13: 78×94 + 60×60, 2023/10/32: 68×95 + 41×37 + 46×28).

## Conclusions

- Difficulty errors on the first 200: 27 → 2 (26 fixed, 1 "broken").
- The "broken" one (2023/11/15) was an error in the manual table: the scan has 4 stars,
  v1 finds 4 (two of them merged from 2 pieces). After fixing the table: 1 error left.
- Not solved yet: pieces of a star that do not overlap, only lie close to each other
  (e.g. 2023/11/11) – next idea: merge with a few px of tolerance.
- TODO: check on all logi + logiMix (`v1_star_merge_all`), especially logiMix where
  stars are about 150×135 px, close to the 155 px limit.

