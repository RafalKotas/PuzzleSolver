# v15_manual_full

## Change

No code change - the same code as v15_clean_digit.
logs_and_notes/architect_manual_features.csv: manual values added for 2026/03-2026/12
(160 rows), so the table now covers almost all logiMix scans (up to 2026/12).

## Why

v0-v15 were measured on 476 puzzles (manual values up to 2026/02). With the full table
the percentages describe (almost) the whole collection, and the next versions are
compared on it. The v15 baselines on the old table stay as they are, so v0-v15 remain
comparable with each other.

## Conclusions

Measurement on the full table:
- puzzles with any feature wrong: 18 (2.9%) - on 476 puzzles it was 16 (3.4%), so the
  new puzzles (2026/03-12) are recognised slightly better than the old ones,
- clue sums: rows = columns 13 (2.1%), rows = houses 8 (1.3%), columns = houses 8
  (1.3%); filename 5 (0.8%) - one new filename error,
- difficulty, height, width: 0 wrong also on the new puzzles (the suspicious manual rows
  - width 29 / 20, filename a07639 - would show up here, so they are fine or corrected).

The comparison with v15_clean_digit shows only zeros: both detected tables come from
the same code, so nothing changed - a check that the measurement is stable.

From now on the versions are compared with v15_manual_full (full manual table).

Next: v16_smooth_rows (row smoothing of the clue digits), v17_house_pieces (houses
broken into pieces).