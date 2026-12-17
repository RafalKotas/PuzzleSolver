# Baselines - history of the Piramids (logiMix) OCR versions

Every folder = results of one code version on all logiMix scans.

Created with:
```
python -m tools.piramids.collect_features --force
python -m tools.piramids.compare_features --manual logs_and_notes/piramids_manual_features.csv --out logs_and_notes/baselines/piramids/<version>
copy review\piramids\piramids_features_detected.csv logs_and_notes\baselines\piramids\<version>\
```

Each folder contains:

| File | Content |
|---|---|
| `NOTES.md` | what changed, why, conclusions (written by hand) + results |
| `features_report.txt` | detected vs `piramids_manual_features.csv` |
| `problems.csv` | puzzles with a wrong feature (the gallery is `review/piramids/problems.html`) |
| `piramids_features_detected.csv` | detected difficulty, filename, height, width, cells, clues |

Checked features: difficulty, filename, height, width. The clues (top / bottom / left / right)
are in the detected CSV, but not compared yet.

Rules:
- commit the code before creating a baseline,
- run with `--force` after a code change (the cache keeps old results),
- after fixing rows of the manual table, re-run only `compare_features` for the older versions.

## Versions

| Version | Change | Any feature wrong |
|---|---|---|
| v0_start | starting point + flood fill seed fix (shared logiMix) | 39/858 (4.5%) |
| v1_grid_angle | rotation angle from the outer grid edges | 42/858 (4.9%) |
| v2_complete_grid | missing grid cells computed (n x n from the cell pitch) | 40/858 (4.7%) |
| v3_stars | stars only above-left of the grid, broken stars merged | 12/858 (1.4%) |
| v4_two | filename: 2 recognized by its diagonal stroke | 9/858 (1.0%) |
| v5_eight | filename: an 8 with two big loops is not a 4 | 8/858 (0.9%) |
