"""
Runs the Piramids (logiMix) pipeline on many scans and collects what was read,
for checking the recognition accuracy with compare_features.py.

For every scan:
  - runs process_piramids_logimix(path, debug=False),
  - stores the detected values: difficulty, filename, height, width, number of grid cells
    (all / detected - the rest was computed by complete_grid),
    and the clue digits around the grid (top / bottom / left / right, "." = no digit;
    recorded only, not compared yet),
  - saves review images (black ink on white paper):
        <tag>_board.jpg     whole puzzle with everything that was read drawn on it:
                            grid cells (green; computed ones orange), clue digits
                            (blue box + red value),
                            stars (yellow, with w x h; the area searched for them orange),
                            filename characters (magenta)
        <tag>_stars.png     stars area, enlarged
        <tag>_id.png        filename area, enlarged

Writes (all inside review/piramids/):
    piramids_features_detected.csv      one row per scan
    cache.json                          detected values; a second run processes only new or
                                        changed scans (or everything with --force)
    images/                             the review images

Usage (from the project root):
    python -m tools.piramids.collect_features --sample 30 --seed 1     # 30 random scans
    python -m tools.piramids.collect_features --limit 50
    python -m tools.piramids.collect_features --year 2024 --month 3
    python -m tools.piramids.collect_features                          # all logiMix scans
    python -m tools.piramids.collect_features --no-run                 # rewrite the CSV from the cache

File selection options (--source --year --month --puzzle --sample --seed --limit) are the same
as in batch_runner.py. With a selection the CSV contains only the selected scans.
Use --force after changing the pipeline code (the cache only checks whether the scan changed).
"""

import argparse
import contextlib
import csv
import io
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import cv2

from processors.common.file_selection import add_filter_arguments, filter_from_args, select_files
from tools.architect.collect_features import (BLUE, GREEN, MAGENTA, RED, YELLOW, label, load_cache, rect,
                                              save_cache, save_crop, shrink)
from utils import list_all_puzzle_files

ORANGE = (0, 140, 255)   # grid cells computed by complete_grid (not detected)

DATA_ROOT = os.path.join("data", "piramids")
SOURCES = ("logiMix",)
OUT_DIR = os.path.join("review", "piramids")
DETECTED_CSV = "piramids_features_detected.csv"
CACHE_VERSION = 3   # 2: cells_detected, 3: stars only in the star area + merged pieces

BOARD_MAX_SIDE = 1400

SIDES = ("top", "bottom", "left", "right")
CSV_COLUMNS = ["source", "year", "month", "puzzle_no", "difficulty", "filename", "height", "width",
               "cells", "cells_detected", *SIDES, "error", "path"]


# ---------------------------------------------------------------------------
# Listing
# ---------------------------------------------------------------------------

def list_puzzles(file_filter=None):
    """Scans in the order source -> year -> month -> puzzle number."""
    paths = [p.replace("\\", "/") for p in list_all_puzzle_files("piramids", DATA_ROOT, list(SOURCES))]
    return [{"path": f.path, "source": f.source, "year": f.year, "month": f.month, "puzzle_no": f.puzzle_no}
            for f in select_files(paths, list(SOURCES), file_filter)
            if f.year and f.month]


def puzzle_tag(it):
    return f"{it['source']}_{it['year']}_{it['month']}_{it['puzzle_no']}"


# ---------------------------------------------------------------------------
# Review images
# ---------------------------------------------------------------------------

def save_review_images(review, out_dir, tag):
    """Writes <tag>_board.jpg, <tag>_stars.png, <tag>_id.png; returns their paths relative to out_dir."""
    paper = 255 - review["image"]                 # pipeline image: ink = 255 -> black ink on white
    img = cv2.cvtColor(paper, cv2.COLOR_GRAY2BGR)

    detected = review.get("cells_detected") or [True] * len(review["cells"])
    for b, found in zip(review["cells"], detected):
        rect(img, b, GREEN if found else ORANGE, 2 if found else 4)
    for side in SIDES:
        for clue in review["clues"][side]:
            if clue is None:
                continue
            b, value = clue
            rect(img, b, BLUE, 3)
            label(img, "?" if value is None else value, b[0] + b[2] + 8, b[1] + 40, RED, scale=1.4, thickness=3)
    if review.get("star_area"):
        x0, y0, x1, y1 = review["star_area"]
        rect(img, (x0, y0, x1 - x0, y1 - y0), ORANGE, 2)
    for b in review["stars"]:
        rect(img, b, YELLOW, 5)
        label(img, f"{b[2]}x{b[3]}", b[0], b[1] + b[3] + 45, YELLOW, scale=1.1, thickness=3)
    for b in review["filename_digits"]:
        rect(img, b, MAGENTA, 4)

    images = {"board": None, "stars": None, "id": None}
    rel = f"images/{tag}_board.jpg"
    cv2.imwrite(os.path.join(out_dir, rel), shrink(img, BOARD_MAX_SIDE), [cv2.IMWRITE_JPEG_QUALITY, 85])
    images["board"] = rel
    for name, boxes, color in (("stars", review["stars"], YELLOW), ("id", review["filename_digits"], MAGENTA)):
        rel = f"images/{tag}_{name}.png"
        if save_crop(paper, boxes, color, os.path.join(out_dir, rel)):
            images[name] = rel
    return images


# ---------------------------------------------------------------------------
# Detection (worker process)
# ---------------------------------------------------------------------------

def clue_text(values):
    return "".join("." if v is None else str(v) for v in values)


def detect_one(path, tag, out_dir):
    from processors.piramids.logiMix.pipeline import process_piramids_logimix

    entry = {"version": CACHE_VERSION, "mtime": os.path.getmtime(path), "error": None,
             "difficulty": None, "filename": None, "height": None, "width": None,
             "cells": None, "cells_detected": None, "clues": {}, "images": {}}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = process_piramids_logimix(path, debug=False)
        entry.update({"difficulty": r["difficulty"], "filename": r["filename"],
                      "height": r["height"], "width": r["width"]})
        review = r.get("review")
        if review is not None:
            entry["cells"] = len(review["cells"])
            entry["cells_detected"] = sum(review.get("cells_detected") or [True] * len(review["cells"]))
            entry["clues"] = {side: clue_text(None if c is None else c[1] for c in review["clues"][side])
                              for side in SIDES}
            entry["images"] = save_review_images(review, out_dir, tag)
        else:
            entry["error"] = "no 'review' key in the pipeline result - update processors/piramids/logiMix/pipeline.py"
    except Exception as e:
        entry["error"] = f"{type(e).__name__}: {e}"
    return entry


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------

def is_fresh(entry, path, out_dir):
    if not entry or entry.get("version") != CACHE_VERSION or entry.get("mtime") != os.path.getmtime(path):
        return False
    return all(os.path.exists(os.path.join(out_dir, rel)) for rel in (entry.get("images") or {}).values() if rel)


def write_detected_csv(items, cache, out_dir):
    path = os.path.join(out_dir, DETECTED_CSV)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for it in items:
            e = cache.get(it["path"], {})
            w.writerow([it["source"], it["year"], it["month"], it["puzzle_no"],
                        e.get("difficulty"), e.get("filename"), e.get("height"), e.get("width"),
                        e.get("cells"), e.get("cells_detected"), *[(e.get("clues") or {}).get(side) for side in SIDES],
                        e.get("error"), it["path"]])
    return path


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=OUT_DIR)
    add_filter_arguments(parser)
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    parser.add_argument("--no-run", action="store_true", help="do not run the pipeline, use the cache only")
    parser.add_argument("--force", action="store_true", help="ignore the cache and process everything again")
    args = parser.parse_args()

    os.makedirs(os.path.join(args.out, "images"), exist_ok=True)
    cache_path = os.path.join(args.out, "cache.json")
    cache = load_cache(cache_path)

    file_filter = filter_from_args(args)
    items = list_puzzles(file_filter)
    print(f"{len(items)} scans ({file_filter.describe()})")

    todo = [] if args.no_run else [it for it in items
                                   if args.force or not is_fresh(cache.get(it["path"]), it["path"], args.out)]
    print(f"to process: {len(todo)} (the rest from the cache)")

    if todo:
        done = 0
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            futures = {pool.submit(detect_one, it["path"], puzzle_tag(it), args.out): it for it in todo}
            for fut in as_completed(futures):
                it = futures[fut]
                try:
                    cache[it["path"]] = fut.result()
                except Exception as e:                    # the worker process itself crashed
                    cache[it["path"]] = {"version": CACHE_VERSION, "mtime": None,
                                         "error": f"{type(e).__name__}: {e}"}
                done += 1
                print(f"\r[{done}/{len(todo)}] {it['path']}".ljust(80), end="", flush=True)
                if done % 25 == 0:
                    save_cache(cache_path, cache)
        print()
        save_cache(cache_path, cache, final=True)

    errors = [it["path"] for it in items if cache.get(it["path"], {}).get("error")]
    if errors:
        print(f"pipeline errors: {len(errors)}")
        for p in errors[:10]:
            print(f"  {p}: {cache[p]['error']}")
    print("Saved:", write_detected_csv(items, cache, args.out))


if __name__ == "__main__":
    main()
