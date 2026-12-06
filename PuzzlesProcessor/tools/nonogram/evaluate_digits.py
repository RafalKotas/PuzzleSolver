"""
Measures digit recognition on a reviewed digits_dataset.

Compares two methods on the same digits:
  - rules     – ocr_digits.classify_digit_by_stats
  - templates – digit_classifier (narrow-shape rule + k nearest templates)

The test is done PUZZLE BY PUZZLE: digits of one puzzle are classified with
templates taken only from the OTHER puzzles (verified digits). Digits from
the same puzzle are almost identical, so testing them against each other
would make the result look better than it really is.

The folder name is used as the reference label; folder "x" (if present)
means "not a digit". A "mistake" can therefore also mean that the file is in
the wrong folder – look at the image: if the method is right, move the file.

Output: disagreements per method, the most common ones and
digits_dataset/evaluation.html with the images where the template method
disagrees with the folder (label: folder → recognized).

Usage (from the PuzzlesProcessor folder):
    python evaluate_digits.py
    python evaluate_digits.py --per-class 100
"""

import argparse
import html
import os
import re
from collections import Counter, defaultdict

import cv2
import numpy as np

from processors.nonogram.logi.digit_classifier import (
    K,
    NARROW_WIDTH,
    classify_by_templates,
    normalize_digit,
)
from processors.nonogram.logi.ocr_digits import classify_digit_by_stats, is_one_shape

DATASET_DIR = "../../digits_dataset"
LABELS = [str(d) for d in range(10)] + ["x"]


def load_dataset(root):
    digits = []
    for sub in ("", "_unverified"):
        for label in LABELS:
            folder = os.path.join(root, sub, label)
            if not os.path.isdir(folder):
                continue
            for name in sorted(os.listdir(folder)):
                if not name.endswith(".png"):
                    continue
                img = cv2.imread(os.path.join(folder, name), cv2.IMREAD_GRAYSCALE)
                digits.append({
                    "path": "/".join(p for p in (sub, label, name) if p),
                    "img": img,
                    "expected": None if label == "x" else int(label),
                    "verified": sub == "",
                    "puzzle": re.sub(r"_(col|row)\d+_n\d+_d\d+\.png$", "", name),
                })
    return digits


def build_templates(digits, per_class):
    """Template tuple (vectors, labels, norms) from verified digits, spread over puzzles."""
    by_label = defaultdict(lambda: defaultdict(list))
    for d in digits:
        if d["verified"] and d["expected"] is not None:
            by_label[d["expected"]][d["puzzle"]].append(d)

    chosen = []
    for label, puzzles in by_label.items():
        queues = [list(q) for q in puzzles.values()]
        taken = 0
        while taken < per_class and any(queues):
            for q in queues:
                if q and taken < per_class:
                    chosen.append(q.pop(0))
                    taken += 1

    vectors = np.array([normalize_digit(d["img"]) for d in chosen])
    labels = np.array([d["expected"] for d in chosen])
    return vectors, labels, (vectors ** 2).sum(axis=1)


def classify_with_templates(img, templates):
    if img.shape[1] < NARROW_WIDTH:
        return 1 if is_one_shape(img) else None
    return classify_by_templates(img, templates, K)


def report(name, digits, key):
    wrong = [d for d in digits if d[key] != d["expected"]]
    wrong_v = sum(d["verified"] for d in wrong)
    print(f"\n{name}: {len(wrong)} disagreements with the folder of {len(digits)} digits "
          f"(verified puzzles: {wrong_v}, WRONG puzzles: {len(wrong) - wrong_v})")
    pairs = Counter((d["expected"], d[key]) for d in wrong)
    for (exp, got), n in pairs.most_common(12):
        exp_s = "x" if exp is None else exp
        got_s = "x" if got is None else got
        print(f"    folder {exp_s} -> recognized {got_s}: {n}")
    return wrong


def save_html(root, wrong):
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Digit evaluation</title><style>",
        "body{font-family:system-ui,sans-serif;margin:20px;background:#f4f4f2}",
        ".d{display:inline-block;margin:3px;text-align:center;font:12px monospace}",
        ".d img{height:56px;background:#000;border:2px solid #000;image-rendering:pixelated;display:block}",
        "</style></head><body><h1>Template method – disagreements with the folder</h1>",
        "<p>Label: <b>folder → recognized</b>. The folder can be the wrong one: if the image shows "
        "the recognized digit, move the file to that folder (or to x/ if it is not a digit). "
        "Hover for the file path.</p>",
    ]
    for d in wrong:
        exp = "x" if d["expected"] is None else d["expected"]
        got = "x" if d["templates"] is None else d["templates"]
        parts.append(f"<div class='d'><img src='{html.escape(d['path'])}' title='{html.escape(d['path'])}'>"
                     f"{exp} → {got}</div>")
    parts.append("</body></html>")
    path = os.path.join(root, "evaluation.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", default=DATASET_DIR)
    parser.add_argument("--per-class", type=int, default=200, help="templates per digit")
    args = parser.parse_args()

    digits = load_dataset(args.dataset)
    puzzles = sorted({d["puzzle"] for d in digits})
    print(f"{len(digits)} digits from {len(puzzles)} puzzles")

    for d in digits:
        d["rules"] = classify_digit_by_stats(d["img"])

    for p in puzzles:
        others = [d for d in digits if d["puzzle"] != p]
        templates = build_templates(others, args.per_class)
        for d in digits:
            if d["puzzle"] == p:
                d["templates"] = classify_with_templates(d["img"], templates)

    report("RULES", digits, "rules")
    wrong = report("TEMPLATES", digits, "templates")
    print("\nSaved:", save_html(args.dataset, wrong))


if __name__ == "__main__":
    main()