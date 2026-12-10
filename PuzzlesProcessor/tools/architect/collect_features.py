"""
Runs the Architect (logiMix) pipeline on many scans and collects what was read,
for checking the recognition accuracy with compare_features.py.

For every scan:
  - runs process_architect_logi_mix(path, debug=False),
  - stores the detected values: difficulty, filename, height, width, row / column
    clues, their sums, number of houses, length of every grid row,
  - saves review images (black ink on white paper):
        <tag>_board.jpg     whole puzzle with everything that was read drawn on it:
                            cells (blue; reconstructed cells purple), houses (green), row clues (red) and column
                            clues (orange) with the read value, stars (yellow, with w x h),
                            the box outside which stars are searched (thin yellow),
                            star candidates rejected inside it (grey, crossed),
                            filename characters (magenta)
        <tag>_stars.png     stars area, enlarged
        <tag>_id.png        filename area, enlarged

Writes (all inside review/architect/):
    architect_features_detected.csv   one row per scan
    cache.json                        detected values; a second run processes only new or
                                      changed scans (or everything with --force)
    images/                           the review images

Usage (from the project root):
    python -m tools.architect.collect_features                    # all architect logiMix scans
    python -m tools.architect.collect_features --year 2024 --month 3
    python -m tools.architect.collect_features --jobs 6            # parallel processes (default: CPUs - 1)
    python -m tools.architect.collect_features --no-run            # rewrite the CSV from the cache only

File selection options (--source --year --month --puzzle --sample --seed --limit) are the
same as in batch_runner.py. With a selection the CSV contains only the selected scans.

Note: the pipeline still writes its usual images to output/architect/... (some of them are
written even with debug=False); that folder can be deleted at any time.
"""

import argparse
import contextlib
import csv
import io
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import cv2

from processors.common.file_selection import add_filter_arguments, filter_from_args, select_files
from utils import list_all_puzzle_files

DATA_ROOT = os.path.join("data", "architect")
SOURCES = ("logiMix",)
OUT_DIR = os.path.join("review", "architect")
DETECTED_CSV = "architect_features_detected.csv"
CACHE_VERSION = 4

BOARD_MAX_SIDE = 1400       # px – longer side of <tag>_board.jpg
CROP_MARGIN = 25            # px around the stars / filename boxes
CROP_SCALE = 2              # enlargement of the stars / filename crops

CSV_COLUMNS = ["source", "year", "month", "puzzle_no", "difficulty", "filename", "height", "width",
               "row_clues", "column_clues", "row_sum", "column_sum", "houses", "grid_row_lengths",
               "synthetic_cells", "error", "path"]


# ---------------------------------------------------------------------------
# Listing
# ---------------------------------------------------------------------------

def list_puzzles(file_filter=None):
    """Scans in the order source -> year -> month -> puzzle number."""
    paths = [p.replace("\\", "/") for p in list_all_puzzle_files("architect", DATA_ROOT, list(SOURCES))]
    return [{"path": f.path, "source": f.source, "year": f.year, "month": f.month, "puzzle_no": f.puzzle_no}
            for f in select_files(paths, list(SOURCES), file_filter)
            if f.year and f.month]


def puzzle_tag(it):
    return f"{it['source']}_{it['year']}_{it['month']}_{it['puzzle_no']}"


# ---------------------------------------------------------------------------
# Review images
# ---------------------------------------------------------------------------

BLUE, GREEN, RED, ORANGE, YELLOW, MAGENTA = (220, 120, 0), (0, 170, 0), (0, 0, 230), (0, 140, 255), \
                                            (0, 200, 230), (200, 0, 200)
PURPLE = (150, 30, 110)
GREY = (140, 140, 140)


def rect(img, b, color, thickness):
    x, y, w, h = b
    cv2.rectangle(img, (x, y), (x + w, y + h), color, thickness)


def label(img, text, x, y, color, scale=1.6, thickness=4):
    cv2.putText(img, str(text), (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255),
                thickness + 6, cv2.LINE_AA)
    cv2.putText(img, str(text), (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def shrink(img, max_side):
    h, w = img.shape[:2]
    k = max_side / max(h, w)
    return cv2.resize(img, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA) if k < 1 else img


def union(boxes, margin, shape):
    """Box around all boxes + margin, clipped to the image; None for no boxes."""
    if not boxes:
        return None
    x0 = max(0, min(b[0] for b in boxes) - margin)
    y0 = max(0, min(b[1] for b in boxes) - margin)
    x1 = min(shape[1], max(b[0] + b[2] for b in boxes) + margin)
    y1 = min(shape[0], max(b[1] + b[3] for b in boxes) + margin)
    return x0, y0, x1, y1


def save_crop(paper, boxes, color, out_path):
    """Enlarged crop around the boxes, boxes drawn; False when there is nothing to crop."""
    area = union(boxes, CROP_MARGIN, paper.shape)
    if area is None:
        return False
    x0, y0, x1, y1 = area
    crop = cv2.cvtColor(paper[y0:y1, x0:x1], cv2.COLOR_GRAY2BGR)
    crop = cv2.resize(crop, None, fx=CROP_SCALE, fy=CROP_SCALE, interpolation=cv2.INTER_NEAREST)
    for i, (x, y, w, h) in enumerate(boxes):
        rect(crop, ((x - x0) * CROP_SCALE, (y - y0) * CROP_SCALE, w * CROP_SCALE, h * CROP_SCALE), color, 2)
    cv2.imwrite(out_path, crop)
    return True


def save_review_images(review, result, out_dir, tag):
    """Writes <tag>_board.jpg, <tag>_stars.png, <tag>_id.png; returns their paths relative to out_dir."""
    paper = 255 - review["image"]                 # pipeline image: ink = 255 -> black ink on white
    board = cv2.cvtColor(paper, cv2.COLOR_GRAY2BGR)

    for row in review["cells"]:
        for b in row:
            rect(board, b, BLUE, 3)
    for b in review.get("synthetic_cells", []):          # reconstructed by complete_grid
        rect(board, b, PURPLE, 6)
    for b in review["houses"]:
        rect(board, b, GREEN, 6)
    for b, v in zip(review["row_digits"], result["tanksInRows"]):
        rect(board, b, RED, 4)
        label(board, v, b[0] - 55, b[1] + b[3] - 10, RED)
    for b, v in zip(review["column_digits"], result["tanksInColumns"]):
        rect(board, b, ORANGE, 4)
        label(board, v, b[0] + 5, b[1] - 15, ORANGE)
    if review.get("content_box"):                       # stars are searched only outside this box
        x0, y0, x1, y1 = review["content_box"]
        rect(board, (x0, y0, x1 - x0, y1 - y0), YELLOW, 2)
    for b in review.get("rejected_stars", []):          # star candidates inside the box
        rect(board, b, GREY, 5)
        cv2.line(board, (b[0], b[1]), (b[0] + b[2], b[1] + b[3]), GREY, 4)
    for b in review["stars"]:
        rect(board, b, YELLOW, 5)
        label(board, f"{b[2]}x{b[3]}", b[0], b[1] + b[3] + 45, YELLOW, scale=1.1, thickness=3)
    for b in review["filename_digits"]:
        rect(board, b, MAGENTA, 4)

    images = {"board": None, "stars": None, "id": None}
    rel = f"images/{tag}_board.jpg"
    cv2.imwrite(os.path.join(out_dir, rel), shrink(board, BOARD_MAX_SIDE), [cv2.IMWRITE_JPEG_QUALITY, 85])
    images["board"] = rel
    for name, boxes, color in (("stars", review["stars"], YELLOW), ("id", review["filename_digits"], MAGENTA)):
        rel = f"images/{tag}_{name}.png"
        if save_crop(paper, boxes, color, os.path.join(out_dir, rel)):
            images[name] = rel
    return images


# ---------------------------------------------------------------------------
# Detection (worker process)
# ---------------------------------------------------------------------------

def detect_one(path, tag, out_dir):
    from processors.architect.logiMix.pipeline import process_architect_logi_mix

    entry = {"version": CACHE_VERSION, "mtime": os.path.getmtime(path), "error": None,
             "difficulty": None, "filename": None, "height": None, "width": None,
             "row_clues": None, "column_clues": None, "houses": None, "grid_row_lengths": None,
             "synthetic_cells": None, "board": None, "images": {}}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = process_architect_logi_mix(path, debug=False)
        board = r["board"]
        entry.update({
            "difficulty": r["difficulty"], "filename": r["filename"],
            "height": r["height"], "width": r["width"],
            "row_clues": [int(v) for v in r["tanksInRows"]],
            "column_clues": [int(v) for v in r["tanksInColumns"]],
            "houses": sum(cell == "H" for row in board for cell in row),
            "board": ["".join("H" if cell == "H" else "." for cell in row) for row in board],
        })
        review = r.get("review")
        if review is not None:
            entry["grid_row_lengths"] = [len(row) for row in review["cells"]]
            entry["synthetic_cells"] = len(review.get("synthetic_cells", []))
            entry["images"] = save_review_images(review, r, out_dir, tag)
        else:
            entry["error"] = "no 'review' key in the pipeline result - update processors/architect/logiMix/pipeline.py"
    except Exception as e:
        entry["error"] = f"{type(e).__name__}: {e}"
    return entry


# ---------------------------------------------------------------------------
# Cache and CSV
# ---------------------------------------------------------------------------

def load_cache(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


SAVE_RETRIES = 10          # Windows: another program (IDE indexer, antivirus, search indexer,
SAVE_RETRY_DELAY = 0.5     # cloud sync) may hold cache.json open for a moment


def save_cache(path, cache, final=False):
    """
        Writes the cache to a .tmp file and replaces cache.json with it. On Windows the
        replace fails while another program has cache.json open, so it is retried.
        If it still fails: an intermediate save is skipped (the next one will try
        again), the final save writes cache.json directly. Returns True when saved.
    """
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=0)
    for _ in range(SAVE_RETRIES):
        try:
            os.replace(tmp, path)
            return True
        except PermissionError:
            time.sleep(SAVE_RETRY_DELAY)
    if not final:
        print(f"\nWARNING: {path} is locked by another program - skipped this save, will retry later")
        return False
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=0)
        os.remove(tmp)
        return True
    except PermissionError:
        raise SystemExit(f"Cannot write {path}: it is locked by another program (close it in the editor / "
                         f"exclude review/ from indexing). The results are saved in {tmp} - rename it to "
                         f"cache.json and run again with --no-run.")


def is_fresh(entry, path, out_dir):
    if not entry or entry.get("version") != CACHE_VERSION or entry.get("mtime") != os.path.getmtime(path):
        return False
    return all(os.path.exists(os.path.join(out_dir, rel)) for rel in (entry.get("images") or {}).values() if rel)


def clues_text(values):
    return "" if values is None else " ".join(str(v) for v in values)


def write_detected_csv(items, cache, out_dir):
    path = os.path.join(out_dir, DETECTED_CSV)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for it in items:
            e = cache.get(it["path"], {})
            rows, cols = e.get("row_clues"), e.get("column_clues")
            w.writerow([it["source"], it["year"], it["month"], it["puzzle_no"],
                        e.get("difficulty"), e.get("filename"), e.get("height"), e.get("width"),
                        clues_text(rows), clues_text(cols),
                        "" if rows is None else sum(rows), "" if cols is None else sum(cols),
                        e.get("houses"), clues_text(e.get("grid_row_lengths")),
                        e.get("synthetic_cells"), e.get("error"), it["path"]])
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