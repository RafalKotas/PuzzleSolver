# tools/architect

Tools for checking the Architect (logiMix) recognition. Run them from the project root.

| Tool | What it does |
|---|---|
| `debug_architect.py` | Runs one scan in debug mode, prints what was read plus the checks, and lists the debug images. |
| `collect_features.py` | Runs the pipeline on many scans and writes `review/architect/architect_features_detected.csv`, `cache.json` and the review images. |
| `compare_features.py` | Compares the detected values with the manual table. Writes the report (percentages and lists), `problems.html` and `problems.csv`. |

## Accuracy check

```
python -m tools.architect.collect_features
python -m tools.architect.compare_features --manual logs_and_notes/architect_manual_features.csv
```

Open `review/architect/problems.html` in the browser.

Checked features: difficulty, filename, height, width (against the manual table) and
rows_columns_sums_consistency, rows_sums_houses_consistency, columns_sums_houses_consistency
(sum of row clues = sum of column clues = number of houses; these need no manual values).

## Manual table

CSV or TSV with a header, for example:

`logs_and_notes/architect_manual_features.csv`, the same layout as the nonogram table:

```
source,year,month,puzzle_no,difficulty,filename,height,width,unique
logiMix,2022,06,6_edited,1,a06318,12,12,Y
logiMix,2022,06,13_1_edited,1,a06319,15,11,Y
```

`puzzle_no` is the scan file name without `.png` (e.g. `13_1_edited`); `06` and `6` are the same month.
Columns the comparison does not use (e.g. `unique`) are ignored. Header names are not case sensitive.

## Baseline

Copy `architect_features_detected.csv` and `architect_features_report.txt` from `review/architect/`
to `logs_and_notes/baselines/architect_v<N>_<name>/` and add a `NOTES.md` (Change / Why / Conclusions).
To compare against a baseline later:

```
python -m tools.architect.compare_features --manual logs_and_notes/architect_manual_features.csv --detected logs_and_notes/baselines/<name>/architect_features_detected.csv --out logs_and_notes/baselines/<name>
```
