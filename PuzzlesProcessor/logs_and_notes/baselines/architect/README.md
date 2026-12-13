# Baselines – history of the Architect OCR versions

Every folder = results of one code version on one set of puzzles.
Created with `python -m tools.architect.make_baseline <name> <selection> [--skip-batch] [--compare-with <older>]`.

Each folder contains:

| File | Content |
|---|---|
| `NOTES.md` | what changed, why, conclusions (written by hand) + results (generated) |
| `commit.txt` | git commit of the code and the selection |
| `batch_report.txt` | OK / WRONG / ERROR per puzzle (not with `--skip-batch`) |
| `architect_features_detected.csv` | detected difficulty, filename, height, width, clues, sums, houses |
| `features_report.txt` | detected vs `architect_manual_features.csv` + consistency checks |
| `problems.csv` | puzzles with a wrong feature (the gallery is `review/architect/problems.html`) |
| `compare_with_<older>.txt` | fixed / broken per feature against the older version |
| `compare_reports_with_<older>.txt` | OK / WRONG / ERROR changes against the older version |

Checked features: difficulty, filename, height, width (against the manual table) and
rows_columns_sums_consistency, rows_sums_houses_consistency, columns_sums_houses_consistency
(sum of row clues = sum of column clues = number of houses).

Rules:
- compare only baselines with the SAME selection (default: all logiMix scans),
- commit the code before creating a baseline,
- after adding or fixing rows of the manual table, refresh the reports with `--only-compare`
  (no re-detection); percentages are counted only over puzzles present in the manual table.

"Compared" = puzzles present both in the manual table and among the scans
(v0-v15: manual table up to 2026/02; from v15_manual_full: up to 2026/12).

## Versions

| Version | Selection | Compared | Change | Any feature wrong |
|---|---|---|---|---|
| v0_start | all logiMix (638) | 476 | starting point: user's pipeline + split of merged cells | 163 (34.2%) |
| v1_merge_digits70 | all logiMix (638) | 476 | merge digits of two-digit clues (centre distance <= 70 px) | 144 (30.3%) |
| v2_rotation_pad | all logiMix (639) | 476 | padded rotation (+ repaired / rescanned scans) | 126 (26.6%) |
| v3_complete_grid | all logiMix (639) | 476 | complete the grid by a lattice fit (cells hidden by broken lines) | 111 (23.5%) |
| v4_stars_outside_content | all logiMix (639) | 476 | stars only outside the grid / clues / ID box | 111 (23.5%) |
| v5_star_merge | all logiMix (639) | 476 | merge pieces of broken stars | 110 (23.3%) |
| v6_seven_middle_strokes | all logiMix (639) | 476 | 7 = at most 2 strokes on a middle vertical line | 46 (9.7%) |
| v7_digit_sizes | all logiMix (639) | 476 | wider clue digit size limits | 43 (9.1%) |
| v8_clues_in_grid_range | all logiMix (639) | 476 | clues only along the grid, content box from clues / grid / ID | 41 (8.7%) |
| v9_filename_one | all logiMix (638) | 476 | filename 1 = digit at most 25 px wide | 32 (6.8%) |
| v10_filename_group | all logiMix (638) | 476 | clean the filename group (specks off the text line) | 31 (6.6%) |
| v11_six_single_stroke | all logiMix (638) | 476 | 6 = one stroke at 20-30% height (no effect) | 31 (6.6%) |
| v12_digit_tree | all logiMix (638) | 476 | decision-tree digit classifier (failed) | 467 (98.9%) |
| v13_two_from_bottom | all logiMix (638) | 476 | digit tree: 2 counted from the bottom (group 0 1 4 7 still wrong) | 304 (64.4%) |
| v14_two_tolerance5 | all logiMix (638) | 476 | digit tree: 2-series from the bottom tolerates 5 odd rows | 19 (4.0%) |
| v15_clean_digit | all logiMix (638) | 476 | retouch clue digits (noise < 100 px, holes < 20 px) | 16 (3.4%) |
| v15_manual_full | all logiMix (638) | 627 | same code as v15, full manual table (up to 2026/12) | 18 (2.9%) |
| v16_smooth_rows | all logiMix (638) | 627 | smooth clue digits row by row (stubs / gaps <= 3 px) | 14 (2.2%) |
| v17_house_pieces | all logiMix (638) | 627 | join pieces of a broken house icon | 13 (2.1%) |
| v18_cut_tails | all logiMix (638) | 627 | remove pieces cut off by the row smoothing (tail under 2) | 13 (2.1%) |
| v19_short_ink4 | all logiMix (638) | 627 | row stubs erased up to 4 px (reverted) | 14 (2.2%) |
| v20_digit_rules | all logiMix (638) | 627 | new digit rules 1 4 2 7 5 6, 0 3 8 9 temporary (6 vs 5 too strict) | 355 (56.6%) |
| v21_six_arc020 | all logiMix (638) | 627 | 6 vs 5: arc threshold 0.55 -> 0.20 | 11 (1.8%) |
| v22_thick_run6 | all logiMix (638) | 627 | thick run for 2 / 7 is 6 px | 8 (1.3%) |