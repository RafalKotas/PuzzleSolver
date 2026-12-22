"""
Runs the number crossword (logiMix) pipeline on many scans and collects what was read, for a
manual review (and later for compare_features.py).

Scans are processed and listed in the natural order source -> year -> month -> puzzle number
(2 before 10, "3_1" before "3_2" before "4"); with --jobs 1 strictly one after another in
that order.

For every scan:
  - runs process_num_crossword_logimix(path, debug=False),
  - stores the detected values: difficulty, filename, grid size, number of white / clue cells,
    the runs with their sums and the consistency problems (check_runs),
  - writes the detected puzzle JSON (grid + runs):  json/<tag>.json
  - saves review images:
        <tag>_board.jpg     left: the board binary (as scanned), right: the board drawn from the
                            detected data - white cells, clue cells with the numbers read
                            (across top-right, down bottom-left), clue cells with a problem
                            outlined red
        <tag>_stars.png     stars, enlarged
        <tag>_id.png        filename, enlarged

Writes (all inside review/num_crossword/):
    num_crossword_features_detected.csv  one row per scan; "sums" = the clue numbers of every
                                         clue cell, "col,row:across/down" ("." = no number),
                                         e.g. "1,1:12/9 4,1:5/."; with --short only
                                         the manual table's columns (source ... clues)
    detected.html                        all scans one below another: images + values
    json/                                detected puzzle JSON per scan
    images/                              the review images
    cache.json                           detected values; a second run processes only new or
                                         changed scans (or everything with --force)

Usage (from the project root):
    python -m tools.num_crossword.collect_features                          # all logiMix scans
    python -m tools.num_crossword.collect_features --year 2024 --month 3
    python -m tools.num_crossword.collect_features --sample 30 --seed 1
    python -m tools.num_crossword.collect_features --jobs 1                 # strictly in order
    python -m tools.num_crossword.collect_features --no-run                 # CSV / HTML from the cache
    python -m tools.num_crossword.collect_features --short                  # CSV: source ... clues only

File selection options (--source --year --month --puzzle --sample --seed --limit) are the same
as in batch_runner.py. With a selection the CSV contains only the selected scans.
Use --force after changing the pipeline code (the cache only checks whether the scan changed).
"""

import argparse
import contextlib
import csv
import html
import io
import os
import re
from concurrent.futures import ProcessPoolExecutor, as_completed

import cv2
import numpy as np

from processors.common.file_selection import add_filter_arguments, filter_from_args, select_files
from tools.architect.collect_features import (GREEN, MAGENTA, RED, YELLOW, load_cache, rect,
                                              save_cache, save_crop, shrink)
from utils import list_all_puzzle_files

DATA_ROOT = os.path.join("data", "num_crossword")
SOURCES = ("logiMix",)
OUT_DIR = os.path.join("review", "num_crossword")
DETECTED_CSV = "num_crossword_features_detected.csv"
DETECTED_HTML = "detected.html"
CACHE_VERSION = 1

BOARD_MAX_SIDE = 1800      # px - longer side of <tag>_board.jpg (both panels)
PANEL_GAP = 30             # px between the two panels

CSV_COLUMNS = ["source", "year", "month", "puzzle_no", "difficulty", "filename", "cols", "rows",
               "white", "clues", "runs", "sums", "problems", "error", "path"]
SHORT_COLUMNS = CSV_COLUMNS[:CSV_COLUMNS.index("clues") + 1]     # --short: the manual table's columns


# ---------------------------------------------------------------------------
# Listing
# ---------------------------------------------------------------------------

def list_puzzles(file_filter=None):
    """Scans in the order source -> year -> month -> puzzle number."""
    paths = [p.replace("\\", "/") for p in list_all_puzzle_files("num_crossword", DATA_ROOT, list(SOURCES))]
    return [{"path": f.path, "source": f.source, "year": f.year, "month": f.month, "puzzle_no": f.puzzle_no}
            for f in select_files(paths, list(SOURCES), file_filter)
            if f.year and f.month]


def puzzle_tag(it):
    return f"{it['source']}_{it['year']}_{it['month']}_{it['puzzle_no']}"


# ---------------------------------------------------------------------------
# Review images
# ---------------------------------------------------------------------------

def put_centered(img, text, cx, cy, size, color):
    """Text centred at (cx, cy), about size px high."""
    scale = size / 22.0
    thickness = max(2, int(size / 12))
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    cv2.putText(img, text, (int(cx - tw / 2), int(cy + th / 2)), cv2.FONT_HERSHEY_SIMPLEX, scale, color,
                thickness, cv2.LINE_AA)


def flagged_clues(problems):
    """Clue cells named in the consistency problems: {(col, row)}."""
    return {(int(c), int(r)) for c, r in re.findall(r"clue \((\d+), (\d+)\)", " ".join(problems))}


def render_detection(shape, cells, clues, problems):
    """The board drawn from the detected data, the same size as the board binary."""
    img = np.full((shape[0], shape[1], 3), 40, np.uint8)
    values = {(c["col"], c["row"]): c for c in clues}
    flagged = flagged_clues(problems)
    for cell in cells["cells"]:
        x0, y0, x1, y1 = cell["box"]
        if cell["kind"] == "white":
            cv2.rectangle(img, (x0 + 3, y0 + 3), (x1 - 3, y1 - 3), (255, 255, 255), -1)
        elif cell["kind"] == "clue":
            cv2.rectangle(img, (x0 + 3, y0 + 3), (x1 - 3, y1 - 3), (90, 90, 90), -1)
            cv2.line(img, (x0 + 3, y0 + 3), (x1 - 3, y1 - 3), (230, 230, 230), 3, cv2.LINE_AA)
            c = values.get((cell["col"], cell["row"]), {})
            q = (x1 - x0) / 4
            if c.get("across_value") is not None:
                put_centered(img, str(c["across_value"]), x1 - q, y0 + q, 0.30 * (y1 - y0), (0, 230, 255))
            if c.get("down_value") is not None:
                put_centered(img, str(c["down_value"]), x0 + q, y1 - q, 0.30 * (y1 - y0), (255, 220, 0))
            if (cell["col"], cell["row"]) in flagged:
                cv2.rectangle(img, (x0 + 3, y0 + 3), (x1 - 3, y1 - 3), RED, 8)
    for x in cells["x_lines"]:
        cv2.line(img, (x, 0), (x, shape[0] - 1), GREEN, 2)
    for y in cells["y_lines"]:
        cv2.line(img, (0, y), (shape[1] - 1, y), GREEN, 2)
    return img


def save_review_images(review, problems, out_dir, tag):
    """Writes <tag>_board.jpg, <tag>_stars.png, <tag>_id.png; returns their paths relative to out_dir."""
    images = {"board": None, "stars": None, "id": None}
    board_bin, cells = review.get("board_image"), review.get("cells")
    if board_bin is not None and cells is not None:
        left = cv2.cvtColor(board_bin, cv2.COLOR_GRAY2BGR)
        right = render_detection(board_bin.shape, cells, review["clues"], problems)
        gap = np.full((board_bin.shape[0], PANEL_GAP, 3), 255, np.uint8)
        rel = f"images/{tag}_board.jpg"
        cv2.imwrite(os.path.join(out_dir, rel), shrink(np.hstack([left, gap, right]), BOARD_MAX_SIDE),
                    [cv2.IMWRITE_JPEG_QUALITY, 85])
        images["board"] = rel
    paper = 255 - review["image"]                 # pipeline image: ink = 255 -> black ink on white
    for name, boxes, color in (("stars", review["stars"], YELLOW), ("id", review["filename_digits"], MAGENTA)):
        rel = f"images/{tag}_{name}.png"
        if save_crop(paper, [tuple(b) for b in boxes], color, os.path.join(out_dir, rel)):
            images[name] = rel
    return images


# ---------------------------------------------------------------------------
# Detection (worker process)
# ---------------------------------------------------------------------------

def sums_text(clues):
    """'col,row:across/down' for every clue cell, '.' = no number; row by row."""
    items = sorted(clues, key=lambda c: (c["row"], c["col"]))
    fmt = lambda v: "." if v is None else str(v)
    return " ".join(f"{c['col']},{c['row']}:{fmt(c.get('across_value'))}/{fmt(c.get('down_value'))}"
                    for c in items)


def detect_one(path, tag, out_dir):
    from processors.num_crossword.logiMix.pipeline import process_num_crossword_logimix
    from processors.num_crossword.logiMix.puzzle_data import to_json_text

    entry = {"version": CACHE_VERSION, "mtime": os.path.getmtime(path), "error": None,
             "difficulty": None, "filename": None, "cols": None, "rows": None, "white": None,
             "clues": None, "runs": None, "sums": None, "problems": [], "json": None, "images": {}}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = process_num_crossword_logimix(path, debug=False)
        entry.update({"difficulty": r["difficulty"], "filename": r["filename"],
                      "problems": r.get("run_problems") or []})
        if r.get("grid_size"):
            entry["cols"], entry["rows"] = r["grid_size"]
            entry["white"] = len(r["white_cells"])
            entry["clues"] = len(r["clue_cells"])
        else:
            entry["error"] = "no cell grid found"
        if r.get("puzzle") is not None:
            entry["runs"] = len(r["puzzle"]["runs"])
            rel = f"json/{tag}.json"
            with open(os.path.join(out_dir, rel), "w", encoding="utf-8") as f:
                f.write(to_json_text(r["puzzle"]))
            entry["json"] = rel
        review = r["review"]
        entry["sums"] = sums_text(review["clues"])
        entry["images"] = save_review_images(review, entry["problems"], out_dir, tag)
    except Exception as e:
        entry["error"] = f"{type(e).__name__}: {e}"
    return entry


# ---------------------------------------------------------------------------
# CSV and HTML
# ---------------------------------------------------------------------------

def is_fresh(entry, path, out_dir):
    if not entry or entry.get("version") != CACHE_VERSION or entry.get("mtime") != os.path.getmtime(path):
        return False
    files = list((entry.get("images") or {}).values()) + [entry.get("json")]
    return all(os.path.exists(os.path.join(out_dir, rel)) for rel in files if rel)


def write_detected_csv(items, cache, out_dir, short=False):
    """One row per scan; short=True: only the columns of the manual table (source ... clues)."""
    path = os.path.join(out_dir, DETECTED_CSV)
    columns = SHORT_COLUMNS if short else CSV_COLUMNS
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(columns)
        for it in items:
            e = cache.get(it["path"], {})
            row = [it["source"], it["year"], it["month"], it["puzzle_no"],
                   e.get("difficulty"), e.get("filename"), e.get("cols"), e.get("rows"),
                   e.get("white"), e.get("clues"), e.get("runs"), e.get("sums"),
                   " | ".join(e.get("problems") or []), e.get("error"), it["path"]]
            w.writerow(row[:len(columns)])
    return path


def write_detected_html(items, cache, out_dir):
    """All scans in order: header with the values, the board image, the stars and filename crops."""
    esc = html.escape
    parts = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>num_crossword - detected</title>",
             "<style>body{font-family:sans-serif;margin:20px}section{border-top:2px solid #888;padding:10px 0}"
             "img{max-width:100%;margin:4px 8px 4px 0;vertical-align:top}.bad{color:#c00}"
             "code{background:#eee;padding:2px 4px}</style></head><body>",
             f"<h1>num_crossword - detected ({len(items)} scans)</h1>"]
    for it in items:
        e = cache.get(it["path"], {})
        title = f"{it['source']} {it['year']}/{it['month']}/{it['puzzle_no']}"
        parts.append(f"<section id='{esc(puzzle_tag(it))}'><h2>{esc(title)}</h2>")
        parts.append(f"<p>filename <b>{esc(str(e.get('filename')))}</b> &middot; difficulty "
                     f"<b>{esc(str(e.get('difficulty')))}</b> &middot; grid {e.get('cols')} x {e.get('rows')} "
                     f"&middot; white {e.get('white')} &middot; clue cells {e.get('clues')} &middot; "
                     f"runs {e.get('runs')} &middot; <code>{esc(it['path'])}</code></p>")
        if e.get("error"):
            parts.append(f"<p class='bad'>error: {esc(e['error'])}</p>")
        for p in e.get("problems") or []:
            parts.append(f"<p class='bad'>{esc(p)}</p>")
        images = e.get("images") or {}
        for name in ("stars", "id"):
            if images.get(name):
                parts.append(f"<img src='{esc(images[name])}' style='max-height:120px'>")
        if images.get("board"):
            parts.append(f"<br><img src='{esc(images['board'])}' loading='lazy'>")
        parts.append("</section>")
    parts.append("</body></html>")
    path = os.path.join(out_dir, DETECTED_HTML)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    return path


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=OUT_DIR)
    add_filter_arguments(parser)
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1),
                        help="worker processes (1 = strictly in the order year -> month -> puzzle number)")
    parser.add_argument("--no-run", action="store_true", help="do not run the pipeline, use the cache only")
    parser.add_argument("--force", action="store_true", help="ignore the cache and process everything again")
    parser.add_argument("--short", action="store_true",
                        help="CSV with the manual table's columns only (source ... clues), easy to copy")
    args = parser.parse_args()

    for sub in ("images", "json"):
        os.makedirs(os.path.join(args.out, sub), exist_ok=True)
    cache_path = os.path.join(args.out, "cache.json")
    cache = load_cache(cache_path)

    file_filter = filter_from_args(args)
    items = list_puzzles(file_filter)
    print(f"{len(items)} scans ({file_filter.describe()})")

    todo = [] if args.no_run else [it for it in items
                                   if args.force or not is_fresh(cache.get(it["path"]), it["path"], args.out)]
    print(f"to process: {len(todo)} (the rest from the cache)")

    def store(it, entry, done):
        cache[it["path"]] = entry
        print(f"\r[{done}/{len(todo)}] {it['path']}".ljust(80), end="", flush=True)
        if done % 25 == 0:
            save_cache(cache_path, cache)

    if todo and args.jobs == 1:
        for done, it in enumerate(todo, 1):
            store(it, detect_one(it["path"], puzzle_tag(it), args.out), done)
    elif todo:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            futures = {pool.submit(detect_one, it["path"], puzzle_tag(it), args.out): it for it in todo}
            for done, fut in enumerate(as_completed(futures), 1):
                it = futures[fut]
                try:
                    entry = fut.result()
                except Exception as e:                    # the worker process itself crashed
                    entry = {"version": CACHE_VERSION, "mtime": None, "error": f"{type(e).__name__}: {e}"}
                store(it, entry, done)
    if todo:
        print()
        save_cache(cache_path, cache, final=True)

    errors = [it["path"] for it in items if cache.get(it["path"], {}).get("error")]
    if errors:
        print(f"pipeline errors: {len(errors)}")
        for p in errors[:10]:
            print(f"  {p}: {cache[p]['error']}")
    with_problems = sum(1 for it in items if cache.get(it["path"], {}).get("problems"))
    print(f"scans with consistency problems: {with_problems}")
    print("Saved:", write_detected_csv(items, cache, args.out, short=args.short))
    print("Saved:", write_detected_html(items, cache, args.out))


if __name__ == "__main__":
    main()
