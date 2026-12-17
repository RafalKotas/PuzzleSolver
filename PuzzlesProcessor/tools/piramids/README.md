# tools/piramids

Accuracy check of the Piramids (logiMix) recognition, the same way as tools/architect.
Run from the project root.

| Tool | What it does |
|---|---|
| `collect_features.py` | Runs the pipeline on the selected scans: `review/piramids/piramids_features_detected.csv`, `cache.json`, review images |
| `compare_features.py` | Detected vs `logs_and_notes/piramids_manual_features.csv`: `features_report.txt`, `problems.html`, `problems.csv` |

Checked features: difficulty, filename, height, width.
The clue digits around the grid (top / bottom / left / right) are written to the detected CSV, but not compared yet.

## A sample

```
python -m tools.piramids.collect_features --sample 30 --seed 1
python -m tools.piramids.compare_features --manual logs_and_notes/piramids_manual_features.csv
```

Selection options as in batch_runner.py (`--source --year --month --puzzle --sample --seed --limit`).
Only puzzles in both tables are compared. After changing the pipeline use `--force`.
