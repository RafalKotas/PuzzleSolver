# v19_short_ink4

## Change

processors/architect/logiMix/ocr_digits.py: ROW_SHORT_INK 3 -> 4 - smooth_rows (part of
clean_digit) erases ink pieces of up to 4 px in a row (was 3 px). The gap filling
(ROW_SHORT_GAP = 3) unchanged.

## Why

An attempt to remove more frayed edges and stubs (e.g. bits under the bottom bar of 2)
that were still splitting rows into several runs after v16 / v18.

## Conclusions

Mixed result, reverted:
- rows = houses 7 -> 6 (1 fixed), but rows = columns sums 9 -> 10 (1 fixed, 2 broken)
  and columns = houses 2 -> 4 (2 broken),
- puzzles with any feature wrong: 13 -> 14 (2.1% -> 2.2%) - worse overall.
4 px is too close to the thin real parts of a digit (ends of arcs in the top / bottom
rows): erasing them changed the run counts of correct digits.

ROW_SHORT_INK back to 3 in the next version; v20 is compared with v18, not with v19.