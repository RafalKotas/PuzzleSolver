# Baselines – history of the Slitherlink OCR versions

Every folder = results of one code version on one set of puzzles.
v0_start was created by hand (collect_features + compare_features --out <folder> + copy of the
detected CSV); later versions with make_baseline, as for Architect.

Each folder contains:

| File | Content |
|---|---|
| `NOTES.md` | what changed, why, conclusions (written by hand) + results |
| `commit.txt` | git commit of the code and the selection (from make_baseline on) |
| `slitherlink_features_detected.csv` | detected difficulty, filename, height, width, grid dots, board |
| `features_report.txt` | detected vs `slitherlink_manual_features.csv` |
| `problems.csv` | puzzles with a wrong feature (the gallery is `review/slitherlink/problems.html`) |
| `compare_with_<older>.txt` | fixed / broken per feature against the older version |

Checked features: difficulty, filename, height, width (against the manual table).

Rules:
- compare only baselines with the SAME selection (default: all logiMix scans),
- commit the code before creating a baseline,
- after adding or fixing rows of the manual table, refresh the reports (compare_features only,
  no re-detection); percentages are counted only over puzzles present in the manual table.

"Compared" = puzzles present both in the manual table and among the scans.

## Versions

| Version | Selection | Compared | Change | Any feature wrong |
|---|---|---|---|---|
| v0_start | all logiMix (560) | 558 | starting point: user's pipeline + review data | 38 (6.8%) |