"""
Collects digit images from Logi / LogiMix nonograms into a labeled dataset.

For every puzzle the clue digits are cut out exactly like in the pipeline
and labeled with the CURRENT classifier (digit_classifier.classify_digit):

    digits_dataset/
        0/ 1/ ... 9/                     – digits from puzzles that pass validation
        x/                               – shapes rejected as "not a digit" (fragments)
        _unverified/0/ ... _unverified/9/ – digits from WRONG puzzles (only with --include-wrong)
        review.html                      – thumbnails per class, most atypical first

Digits from puzzles that pass validation (row sum == column sum) are almost
always labeled correctly. The review page sorts each class by how different
a digit is from the class average, so mislabeled digits end up at the top.
Fix a wrong label by moving the file to the right folder, then rebuild the page.

File names: <source>_<year>_<month>_<puzzle>_<col|row><cell>_n<number>_d<digit>.png
    e.g. logi_2023_10_13_col05_n2_d0.png = column 5 (from 0), 3rd number, 1st digit

Usage (from the PuzzlesProcessor folder):
    python collect_digits.py                       # all logi + logiMix nonograms
    python collect_digits.py --limit 30            # first 30 puzzles (in sorted order)
    python collect_digits.py --sample 50           # 50 puzzles spread evenly over all files
    python collect_digits.py --include-wrong       # also keep digits from WRONG puzzles
    python collect_digits.py --review              # only rebuild review.html (after moving files)
    python collect_digits.py --force               # delete an existing dataset and collect again
"""

import argparse
import html
import os
import shutil
import sys

import cv2
import numpy as np

from processors.common.debug_images import DebugImages
from processors.nonogram.logi.clue_sequences import COLUMNS, ROWS, compute_cell_bounds, find_grid_lines
from processors.nonogram.logi.ocr_common import trim_edges
from processors.nonogram.logi.digit_classifier import classify_digit
from processors.nonogram.logi.ocr_digits import (
    crop_digits,
    detect_digit_components,
    group_digits_into_numbers,
)
from processors.nonogram.logi.pipeline import extract_areas
from processors.nonogram.logi.preprocessing import preprocess_image
from utils import list_all_puzzle_files, validate_nonogram_sequences

DEFAULT_OUT = "digits_dataset"
UNVERIFIED = "_unverified"
CLASSES = [str(d) for d in range(10)] + ["x"]   # x = rejected fragment
NORM_SIZE = (16, 24)          # (width, height) used to compare digits on the review page
MAX_THUMBS_PER_CLASS = 400    # the most atypical ones are shown; the rest are only counted


# --------------------------------------------------------------------------- #
# Cutting digits out of one puzzle
# --------------------------------------------------------------------------- #

def cell_digits(area_img, axis):
    """
        Same steps as clue_sequences.read_clue_sequences, but returns the digit images:
        list over cells -> list over numbers -> list of digit images (left → right).
    """
    img = np.ascontiguousarray(area_img.T) if axis.transpose else area_img
    groups, _ = find_grid_lines(img, axis)

    cells = []
    for left, right in compute_cell_bounds(groups, axis.include_lines):
        cell = img[:, left:right + 1]
        if axis.transpose:
            cell = np.ascontiguousarray(cell.T)
        cell = trim_edges(cell)
        components = detect_digit_components(cell)
        numbers = group_digits_into_numbers(components, axis.digits_axis, axis.digits_tolerance)
        cells.append(crop_digits(cell, numbers))
    return cells


def to_number(digit_labels):
    """Same as classify_number: fragments (None) are skipped, None if nothing is left."""
    digits = [d for d in digit_labels if d is not None]
    if not digits:
        return None
    value = 0
    for d in digits:
        value = value * 10 + d
    return value


def process_puzzle(path):
    """
        Returns (valid, digits) where digits is a list of
        (label, name_suffix, image) for every digit in the puzzle.
    """
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(path)

    no_images = DebugImages("", enabled=False)
    bin_full, grid = preprocess_image(img, "x", no_images)
    areas = extract_areas(bin_full, grid, "x", no_images)

    digits = []
    sequences = {}
    for axis, tag in [(COLUMNS, "col"), (ROWS, "row")]:
        seqs = []
        for c, numbers in enumerate(cell_digits(areas[axis.name], axis)):
            seq = []
            for n, number_digits in enumerate(numbers):
                labels = [classify_digit(d) for d in number_digits]
                number = to_number(labels)
                if number is not None:
                    seq.append(number)
                for k, (label, digit_img) in enumerate(zip(labels, number_digits)):
                    digits.append(("x" if label is None else label, f"{tag}{c:02d}_n{n}_d{k}", digit_img))
            seqs.append(seq)
        sequences[axis.name] = seqs

    validation = validate_nonogram_sequences({
        "height": len(sequences["rows"]),
        "width": len(sequences["columns"]),
        "rowSequences": sequences["rows"],
        "columnSequences": sequences["columns"],
    })
    return validation["valid"], digits


def puzzle_tag(path):
    """data/nonogram/logi/2023/10/13.png -> logi_2023_10_13"""
    parts = path.replace("\\", "/").split("/")
    parts = parts[parts.index("nonogram") + 1:] if "nonogram" in parts else parts[-4:]
    parts[-1] = os.path.splitext(parts[-1])[0]
    return "_".join(parts)


# --------------------------------------------------------------------------- #
# Review page
# --------------------------------------------------------------------------- #

def normalize(img):
    return cv2.resize(img, NORM_SIZE, interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def class_files_sorted(class_dir):
    """Files of one class, most atypical first (distance from the class average)."""
    files = sorted(f for f in os.listdir(class_dir) if f.endswith(".png"))
    if not files:
        return []
    imgs = [normalize(cv2.imread(os.path.join(class_dir, f), cv2.IMREAD_GRAYSCALE)) for f in files]
    mean = np.mean(imgs, axis=0)
    dists = [float(np.mean((im - mean) ** 2)) for im in imgs]
    return [f for _, f in sorted(zip(dists, files), reverse=True)]


def build_review(out_dir):
    sections = [("", "Verified (puzzles that pass validation)")]
    if os.path.isdir(os.path.join(out_dir, UNVERIFIED)):
        sections.append((UNVERIFIED, "Unverified (puzzles marked WRONG)"))

    parts = [
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>Digit dataset review</title><style>",
        "body{font-family:system-ui,sans-serif;margin:20px;background:#f4f4f2;color:#222}",
        "h1{font-size:20px}h2{font-size:17px;margin-top:30px}h3{font-size:15px;margin:18px 0 6px}",
        ".grid{display:flex;flex-wrap:wrap;gap:3px}",
        ".grid img{height:48px;background:#000;border:2px solid #000;image-rendering:pixelated;cursor:pointer}",
        ".grid img:hover{border-color:#e33}",
        "#bar{position:fixed;bottom:0;left:0;right:0;background:#222;color:#fff;padding:8px 14px;",
        "font:13px monospace}p{font-size:14px;max-width:900px}",
        "</style></head><body><h1>Digit dataset review</h1>",
        "<p>Each class is sorted from the most atypical digit to the most typical one, "
        "so wrong labels are usually at the top. Click a digit to see its path. "
        "Move wrong files to the right folder, then run <code>python collect_digits.py --review</code>.</p>",
    ]
    for sub, title in sections:
        parts.append(f"<h2>{html.escape(title)}</h2>")
        for cls in CLASSES:
            class_dir = os.path.join(out_dir, sub, cls)
            files = class_files_sorted(class_dir) if os.path.isdir(class_dir) else []
            shown = files[:MAX_THUMBS_PER_CLASS]
            more = f" – showing the {len(shown)} most atypical" if len(files) > len(shown) else ""
            parts.append(f"<h3>{cls} — {len(files)} examples{more}</h3><div class='grid'>")
            for f in shown:
                rel = "/".join(p for p in (sub, cls, f) if p)
                parts.append(f"<img src='{html.escape(rel)}' title='{html.escape(rel)}' "
                             f"onclick=\"document.getElementById('bar').textContent='{html.escape(rel)}'\">")
            parts.append("</div>")
    parts.append("<div id='bar'>click a digit to see its path</div><div style='height:40px'></div></body></html>")

    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "review.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    return path


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def collect(paths, out_dir, include_wrong):
    stats = {"OK": 0, "WRONG": 0, "ERROR": 0}
    counts = {}

    for i, path in enumerate(paths, start=1):
        try:
            valid, digits = process_puzzle(path)
        except Exception as e:
            stats["ERROR"] += 1
            print(f"[{i}/{len(paths)}] ERROR  {path}: {type(e).__name__}: {e}")
            continue

        status = "OK" if valid else "WRONG"
        stats[status] += 1
        print(f"[{i}/{len(paths)}] {status:<6} {path}  ({len(digits)} digits)")

        if not valid and not include_wrong:
            continue

        base_dir = out_dir if valid else os.path.join(out_dir, UNVERIFIED)
        tag = puzzle_tag(path)
        for label, suffix, digit_img in digits:
            class_dir = os.path.join(base_dir, str(label))
            os.makedirs(class_dir, exist_ok=True)
            cv2.imwrite(os.path.join(class_dir, f"{tag}_{suffix}.png"), digit_img)
            key = (status, str(label))
            counts[key] = counts.get(key, 0) + 1

    print("\nPuzzles:", ", ".join(f"{k}: {v}" for k, v in stats.items()))
    for status in ("OK", "WRONG"):
        row = [f"{c}: {counts.get((status, c), 0)}" for c in CLASSES]
        if any(counts.get((status, c), 0) for c in CLASSES):
            label = "verified" if status == "OK" else "unverified"
            print(f"Digits ({label}): " + ", ".join(row))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="PNG files; default: all files in data/nonogram (logi, logiMix)")
    parser.add_argument("--limit", type=int, default=None, help="first N puzzles (in sorted order)")
    parser.add_argument("--sample", type=int, default=None,
                        help="N puzzles spread evenly over all files (all sources and years)")
    parser.add_argument("--out", default=DEFAULT_OUT, help=f"output folder (default: {DEFAULT_OUT})")
    parser.add_argument("--include-wrong", action="store_true", help="also save digits from WRONG puzzles")
    parser.add_argument("--review", action="store_true", help="only rebuild review.html")
    parser.add_argument("--force", action="store_true", help="delete an existing dataset first")
    args = parser.parse_args()

    if args.review:
        if not os.path.isdir(args.out):
            sys.exit(f"'{args.out}' does not exist yet – collect the digits first:\n"
                     f"    python collect_digits.py --include-wrong")
        print("Saved:", build_review(args.out))
        return

    if os.path.isdir(args.out) and os.listdir(args.out):
        if not args.force:
            sys.exit(f"'{args.out}' already exists and is not empty. Files you moved by hand would be "
                     f"overwritten or duplicated. Use --review to rebuild the page, "
                     f"or --force to delete it and collect again.")
        shutil.rmtree(args.out)

    paths = args.paths or list_all_puzzle_files("nonogram", "../../data/nonogram", ["logi", "logiMix"])
    if args.sample and args.sample < len(paths):
        # evenly spaced indices: first file, last file and everything in between
        idx = np.linspace(0, len(paths) - 1, args.sample).round().astype(int)
        paths = [paths[i] for i in sorted(set(idx))]
    if args.limit:
        paths = paths[:args.limit]

    collect(paths, args.out, args.include_wrong)
    print("Saved:", build_review(args.out))


if __name__ == "__main__":
    main()
