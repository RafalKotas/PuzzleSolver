# v9_filename_one

## Change

- processors/common/ocr_digits_common.py: recognize_filename_digits(..., max_one_width=22)
  - new parameter passed to classify_digit_by_stats (rule "width < max_one_width -> 1");
  the default 22 keeps the old behaviour for the other puzzles that use it
  (nonograms have their own processors/nonogram/logi/ocr_filename.py - not affected).
- processors/architect/logiMix/pipeline.py: FILENAME_ONE_WIDTH_LIMIT passed as
  max_one_width - a filename digit up to 25 px wide is 1.
- tools/architect/collect_features.py (no effect on results): save_cache retries the
  replace of cache.json (Windows: file locked by the IDE / antivirus), skips an
  intermediate save if still locked, writes directly on the final save.

## Why

In the filename 1 was read as 4 in 8 puzzles: a06318 (read a06348), a06721 (a06724),
a06812 / a06813 / a06814 (a06842 / a06843 / a06844), a07116 (a07416), a07139 (a07439),
a07140 (a07440).
Measured: 1 is ~22-23 px wide, the other digits 37-41 px (the gallery crops are 2x
enlarged: 45-47 vs 75-83 px there). With the old limit (< 22 px) such a 1 went on to the
next rule, which sees a vertical stem in the right half -> 4.
25 px: just above the widest 1, still far below the narrowest other digit (37 px).

## Conclusions

It works, exactly as expected:
- filename 13 -> 5 (all 8 listed puzzles fixed, 0 broken),
- other features unchanged,
- puzzles with any feature wrong: 41 -> 32 (8.7% -> 6.8%).

The 25 px limit leaves only ~2-3 px above the measured 1 (22-23 px); a thicker print of 1
could still pass it - if a 1 -> 4 comes back, raise it towards 30 (the gap to the other
digits allows it).

Note: 638 scans instead of 639 (one scan removed / renamed since v8), so "wrong before"
in the comparison (filename 13) differs from the v8 summary (14).

What is left:
- clue sums: rows = columns 24, rows = houses 17, columns = houses 16 (3.4-5.1%),
- filename 5 (1.1%).

Next: group the remaining clue / house errors in problems.html and fix the biggest group.