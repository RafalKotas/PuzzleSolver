# v10_filename_group

## Change

- processors/common/logiMix/pre_pipeline.py:
  - clean_filename_group(components, expected_count=6): removes from the filename group
    (find_filename_group) the components that are not filename characters:
    - too small: height < FILENAME_MIN_HEIGHT (0.5) · median character height,
    - off the text line: centre more than FILENAME_MAX_CENTRE_SHIFT (0.5) · median
      height above / below the median centre of the group;
    if more than 6 are left, the 6 rightmost are kept (the ID ends at its right edge).
    The "a" is lower than the digits only by ~1/4 of their height, so it stays.
  - run_logi_mix_pre_pipeline(..., clean_filename=False): when True, the group is cleaned
    twice - before the rotation angle is computed and after the rotation. Default False:
    other logiMix puzzles unchanged (nonograms do not use this file).
- processors/architect/logiMix/pipeline.py: clean_filename=True.

## Why

A speck just below-left of the "a" was taken into the filename group (7 components).
Sorted left to right it came first, recognize_filename_digits skips only the first one
(as the "a"), so the "a" was read as a digit: a06409 read as a606409.
The angle of the rotation is computed from the first digit and the last character of
the group, so the speck also shifted the angle (the "a" was used as the first digit).

## Conclusions

It works, nothing broken:
- filename 5 -> 4 (a06409 fixed),
- puzzles with any feature wrong: 32 -> 31 (6.8% -> 6.6%),
- on all 638 scans each consistency check improved by 1 (28 -> 27, 20 -> 19,
  20 -> 19): probably a scan not in the manual table that had a speck in its
  filename group, so the cleaned group also gave a better rotation angle.

The 4 filename errors left are blurry / damaged prints - no simple rule will fix them;
filename is done for now (0.8%).

What is left:
- clue sums: rows = columns 24, rows = houses 17, columns = houses 16 (3.4-5.1%).

Next: group the remaining clue / house errors in problems.html and fix the biggest group.