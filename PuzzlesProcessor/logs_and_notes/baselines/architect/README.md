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

## Versions

| Version | Selection | Manual rows | Change | Any feature wrong |
|---|---|---|---|---|
| v0_start | all logiMix (638) | 478 | starting point: user's pipeline + split of merged cells | see NOTES |
| v1_merge_digits70 | all logiMix (638) | 476 | merge digits of two-digit clues (centre distance <= 70 px) | 144 (30.3%) |