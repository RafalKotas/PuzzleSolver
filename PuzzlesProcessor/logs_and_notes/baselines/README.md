# Baselines – history of the nonogram OCR versions

Every folder = results of one code version on one set of puzzles.
Created with `python -m tools.nonogram.make_baseline <name> <selection> [--compare-with <older>]`.

Each folder contains:

| File | Content |
|---|---|
| `NOTES.md` | what changed, why, conclusions (written by hand) + results (generated) |
| `commit.txt` | git commit of the code and the selection |
| `batch_report.txt` | OK / WRONG / ERROR per puzzle |
| `nonogram_features_detected.csv` | detected difficulty, filename, height, width |
| `features_report.txt` | detected vs `nonogram_manual_features.csv` |
| `compare_with_<older>.txt` | fixed / broken per feature against the older version |
| `compare_reports_with_<older>.txt` | OK / WRONG / ERROR changes against the older version |

Rules:
- compare only baselines with the SAME selection (e.g. `--source logi logiMix --limit 200`),
- commit the code before creating a baseline,
- after fixing the manual table, refresh the reports with `--only-compare` (no re-detection).

## Versions

| Version | Selection | Change | Difficulty wrong | Filename wrong | Height wrong | Width wrong |
|---|---|---|---|---|---|---|
| v0_first200 | logi+logiMix, first 200 | starting point | see NOTES | | | |
| v1_star_merge | logi+logiMix, first 200 | stars: drop noise, merge overlapping pieces | see NOTES | | | |
