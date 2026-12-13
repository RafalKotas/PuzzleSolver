# Nonogram tools (Logi / LogiMix)

Helper scripts for developing and checking the Logi / LogiMix nonogram pipeline
(`processors/nonogram/logi/`). They do **not** change the pipeline results – they
only run it, show what it does and compare it with reference data.

## How to run

Always from the **project root** (`PuzzlesProcessor/`), as a module with `-m`
(dots instead of slashes, no `.py`):

```
python -m tools.nonogram.review_gallery --no-run
```

`python tools/nonogram/review_gallery.py` does **not** work – Python would not see
the project root and `import processors` fails. With `-m` the project root stays the
current folder, so all paths (`data/`, `review/`, `logs_and_notes/` …) are relative to it.

Every script has `--help`.

## Choosing which puzzles to process

`batch_runner.py` and `review_gallery` take the same selection options
(`processors/common/file_selection.py`):

| Option | Meaning |
|---|---|
| `--source logi logiMix` | only these sources |
| `--year 2023 2024` | only these years |
| `--month 10 11` | only these months (`7` and `07` are the same) |
| `--puzzle 5 18_19` | only these puzzle numbers (file name without `.png`) |
| `--sample 200 --seed 1` | 200 files at random; the same seed gives the same files |
| `--limit 200` | the first 200 files after the other filters |

Files are ordered source → year → month → puzzle number. `batch_runner.py ... --dry-run`
only lists the selected files. For a partial run write the report elsewhere, so the full
report is kept:

```
python batch_runner.py nonogram --source logi --year 2023 --month 11 --report logs_and_notes/batch_report_2023_11.txt
python batch_runner.py nonogram --sample 200 --seed 1 --report logs_and_notes/batch_report_sample200.txt
```

## Inputs

| Path | What it is |
|---|---|
| `data/nonogram/logi/<year>/<month>/<no>.png`, `data/nonogram/logiMix/...` | scans |
| `data/nonogram/templates/logi_digits/` | digit templates (clue OCR), built by `build_digit_templates` |
| `data/nonogram/templates/logi_nonograms/filename_chars/` | character templates for the puzzle ID (filename) |
| `logs_and_notes/nonogram_manual_features.csv` | reference table written by hand: `source,year,month,puzzle_no,difficulty,filename,height,width,unique` |
| `digits_dataset_reviewed/` | hand-checked digit images `0/ … 9/ x/` – source for the templates |

## Workflows

### 1. Process everything and find problems

```
python batch_runner.py nonogram                                    # -> logs_and_notes/batch_report.txt
python -m tools.common.compare_reports logs_and_notes/batch_report_before.txt logs_and_notes/batch_report.txt
python -m tools.nonogram.gallery                                   # -> gallery/index.html (ERROR / WRONG scans)
```

Before changing the pipeline, copy `batch_report.txt` to `batch_report_before.txt`
(and optionally `nonogram_ocr_generated/` to `nonogram_ocr_generated_before/`), so you can
compare afterwards. `python -m tools.common.compare_json_dirs <before> <after>` compares the JSON files.

### 2. Look into one puzzle

```
python -m tools.nonogram.debug_nonogram data/nonogram/logi/2024/06/20.png
python -m tools.nonogram.preview_nonogram data/nonogram/logi/2024/06/20.png
python -m tools.nonogram.inspect_digits data/nonogram/logi/2024/06/20.png
```

| Tool | Shows | Output |
|---|---|---|
| `debug_nonogram` | sequences with their sums, validation errors, intermediate images | console + `output/nonogram/.../<no>/` |
| `preview_nonogram` | preprocessing step by step: binary image, grid, tilt points, areas, ID characters | `preview/nonogram_preprocessing.html` |
| `inspect_digits` | every shape in every clue cell: DIGIT / UNCERTAIN / FRAGMENT / REJECTED / EMPTY NUMBER | `inspect/<tag>/report.html` |

`inspect_digits --from-report logs_and_notes/batch_report.txt --status WRONG --limit 20`
takes the puzzles from the batch report.

### 3. Digit templates (clue OCR)

```
python -m tools.nonogram.collect_digits --sample 100        # -> digits_dataset/0..9, x/, review.html
#   check digits_dataset/review.html, move wrong images to the right folder
#   (or keep the hand-checked set in digits_dataset_reviewed/)
python -m tools.nonogram.build_digit_templates --dataset digits_dataset_reviewed --force
python -m tools.nonogram.evaluate_digits --dataset digits_dataset_reviewed
```

`evaluate_digits` tests puzzle by puzzle (templates only from the other puzzles), so the
accuracy is honest.

### 4. Difficulty, filename and dimensions

```
python -m tools.nonogram.review_gallery                    # -> review/index.html, review/nonogram_features_detected.csv
python -m tools.nonogram.compare_features --manual logs_and_notes/nonogram_manual_features.csv
python -m tools.nonogram.difficulty_gallery --manual logs_and_notes/nonogram_manual_features.csv
```

| Tool | Does | Output |
|---|---|---|
| `review_gallery` | detects difficulty / filename / height / width for every scan (parallel, cached), page to review them by hand with ← → and Enter, export to CSV | `review/index.html`, `review/nonogram_features_detected.csv`, `review/cache.json` |
| `compare_features` | detected vs manual: wrong filename length, wrong filename characters, wrong difficulty / height / width, with % | `logs_and_notes/features_report.txt` |
| `difficulty_gallery` | puzzles with wrong difficulty, every component of the stars area boxed (green = counted, red = rejected, with size) | `review/difficulty.html` |
| `problems_gallery` | every puzzle with at least one wrong feature (difficulty, filename, height, width, row sum ≠ column sum): ✓/✗ table, scan, stars, ID, clue areas; `problems.csv` with a rescan suggestion | `review/problems.html`, `review/problems.csv` |
| `filename_gallery` | puzzles with wrong filename, split into wrong length / wrong characters; every character box with the recognized character (green = same as manual, red = different) | `review/filename.html` |

`review_gallery` options: the selection options above (part of the scans), `--no-run` (only rebuild
the page and the CSV from the cache), `--force` (detect everything again, e.g. after changing
the pipeline), `--jobs N`.
Review work done on the page is stored in the browser – export the CSV from time to time.

### 5. Is the new version better? (baselines)

One command does all of it (see `logs_and_notes/baselines/README.md`):

```
python -m tools.nonogram.make_baseline v1_star_merge --source logi logiMix --limit 200 --compare-with v0_first200
python -m tools.nonogram.make_baseline v1_star_merge --source logi logiMix --limit 200 --compare-with v0_first200 --only-compare
```

The second form only refreshes the reports (e.g. after fixing the manual table).
The single steps, if you need them:

Keep the results of every version in its own folder, e.g. `logs_and_notes/baselines/nonogram/v0_first200/`:
`commit.txt`, `batch_report.txt`, `features_report.txt`, `nonogram_features_detected.csv`.
After changing the code, run the same selection again (`review_gallery --force`, because the
cache does not know the code changed) into a new folder and compare:

```
python -m tools.common.compare_reports logs_and_notes/baselines/nonogram/v0_first200/batch_report.txt logs_and_notes/baselines/nonogram/v1_star_merge/batch_report.txt
python -m tools.nonogram.compare_feature_versions --manual logs_and_notes/nonogram_manual_features.csv --before logs_and_notes/baselines/nonogram/v0_first200/nonogram_features_detected.csv --after logs_and_notes/baselines/nonogram/v1_star_merge/nonogram_features_detected.csv --out logs_and_notes/baselines/nonogram/v1_star_merge/compare_with_v0.txt
```

`compare_feature_versions` prints for each feature: errors before / after, fixed, broken
(right before, wrong now – those need a look).

## Output folders

All of them can be deleted – the tools create them again.

| Folder | Created by | Note |
|---|---|---|
| `output/` | pipeline in debug mode, `debug_nonogram` | intermediate images |
| `preview/` | `preview_nonogram` | |
| `inspect/` | `inspect_digits` | |
| `gallery/` | `gallery` | |
| `review/` | `review_gallery`, `difficulty_gallery` | `cache.json` saves re-running detection on all scans (minutes) |
| `digits_dataset/` | `collect_digits` | raw, not checked by hand |
| `<puzzle>_ocr_generated/` | `batch_runner` | the results (JSON) – keep |

Do **not** delete: `data/`, `logs_and_notes/` (manual table, reports), `digits_dataset_reviewed/`
(checked by hand).
