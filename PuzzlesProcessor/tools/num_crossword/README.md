# tools/num_crossword

Accuracy check of the number crossword (logiMix) recognition, the same way as tools/piramids.
Run from the project root.

| Tool | What it does |
|---|---|
| `collect_features.py` | Runs the pipeline on the selected scans in the order year -> month -> puzzle number: `review/num_crossword/num_crossword_features_detected.csv`, `detected.html`, detected puzzle JSON per scan (`json/`), review images, `cache.json` |

Collected: difficulty, filename, grid size (cols x rows), number of white / clue cells, number of
runs, the clue numbers (`sums`: `col,row:across/down`, `.` = no number) and the consistency
problems of the runs (a run without digits, digits without a run, an impossible sum).

`detected.html` shows every scan: the stars and filename crops and the board - left as scanned,
right drawn from the detected data (across numbers yellow, down numbers blue, clue cells with a
problem outlined red). Comparing the two halves is enough to find the misread puzzles.

## Commands

```
python -m tools.num_crossword.collect_features                        # all scans
python -m tools.num_crossword.collect_features --year 2024 --month 3
python -m tools.num_crossword.collect_features --jobs 1               # strictly one after another
python -m tools.num_crossword.collect_features --no-run               # CSV / HTML from the cache
python -m tools.num_crossword.collect_features --short                # CSV: source ... clues only (as the manual table)
```

Selection options as in batch_runner.py (`--source --year --month --puzzle --sample --seed --limit`).
After changing the pipeline use `--force`.
