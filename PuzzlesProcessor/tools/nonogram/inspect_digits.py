"""
Digit-level inspection of Logi / LogiMix nonograms – WITHOUT touching any results.

For every clue cell (column / row) it shows ALL shapes found in the cell and
what happened to each of them:

    DIGIT      accepted by the size filter and recognized (with the method,
               the distance to the nearest template and the runner-up digit)
    UNCERTAIN  recognized, but far from every template or close to another digit
    FRAGMENT   accepted by the size filter, but narrow and not shaped like '1'
               -> classified as "not a digit" (None)
    REJECTED   NOT passed to recognition because of its size (too narrow, too
               wide, too short, too tall) – listed only if it could be a digit
               or a piece of one; dust, grid lines and line slivers are only counted
    EMPTY NUMBER  a number made only of fragments -> the pipeline returns None
               (this is what causes "TypeError: ... 'int' and 'NoneType'")

Nothing is written to output/, to *_ocr_generated/ or to the batch report.
Only to:  inspect/<puzzle>/report.html   and   inspect/index.html

Usage (from the PuzzlesProcessor folder):
    python inspect_digits.py data/nonogram/logi/2023/11/13.png
    python inspect_digits.py <png> <png> ...
    python inspect_digits.py --from-report logs_and_notes/batch_report.txt            # all ERROR NoneType
    python inspect_digits.py --from-report logs_and_notes/batch_report.txt --status WRONG
    python inspect_digits.py --from-report ... --limit 10
"""

import argparse
import base64
import html
import os
import re
import traceback

import cv2
import numpy as np

from processors.common.debug_images import DebugImages
from processors.nonogram.logi.clue_sequences import COLUMNS, ROWS, compute_cell_bounds, find_grid_lines
from processors.nonogram.logi.digit_classifier import (
    NARROW_WIDTH,
    load_templates,
    normalize_digit,
)
from processors.nonogram.logi.ocr_common import trim_edges
from processors.nonogram.logi.ocr_digits import (
    DIGIT_MAX_HEIGHT,
    DIGIT_MAX_WIDTH,
    DIGIT_MIN_HEIGHT,
    DIGIT_MIN_WIDTH,
    classify_digit_by_stats,
    group_digits_into_numbers,
    is_one_shape,
)
from processors.nonogram.logi.pipeline import extract_areas
from processors.nonogram.logi.preprocessing import preprocess_image

OUT_DIR = "inspect"

DUST_AREA = 15            # smaller shapes are dust: counted, not listed
UNCERTAIN_DISTANCE = 12   # nearest template farther than this -> UNCERTAIN
UNCERTAIN_MARGIN = 1.25   # runner-up digit within 1.25× of the best distance -> UNCERTAIN

# BGR colors of the boxes
COLORS = {
    "DIGIT": (0, 200, 0),
    "UNCERTAIN": (0, 200, 255),
    "FRAGMENT": (0, 0, 255),
    "REJECTED": (255, 0, 255),
}


# --------------------------------------------------------------------------- #
# Analysis of one cell
# --------------------------------------------------------------------------- #

def size_problems(w, h):
    problems = []
    if w < DIGIT_MIN_WIDTH:
        problems.append(f"width {w} < {DIGIT_MIN_WIDTH}")
    if w > DIGIT_MAX_WIDTH:
        problems.append(f"width {w} > {DIGIT_MAX_WIDTH}")
    if h < DIGIT_MIN_HEIGHT:
        problems.append(f"height {h} < {DIGIT_MIN_HEIGHT}")
    if h > DIGIT_MAX_HEIGHT:
        problems.append(f"height {h} > {DIGIT_MAX_HEIGHT}")
    return problems


def could_be_digit(w, h):
    """
        Rejected shapes worth showing: roughly digit-sized or a sizeable piece of one.
        Not shown: grid lines (much longer than a digit) and 1–2 px slivers at the edges.
    """
    if w > 2 * DIGIT_MAX_WIDTH or h > 2 * DIGIT_MAX_HEIGHT:   # grid line / cell frame
        return False
    if w <= 2 or h <= 2:                                       # sliver of a line
        return False
    return h >= DIGIT_MIN_HEIGHT * 0.5 or (w >= DIGIT_MIN_WIDTH and h >= DIGIT_MIN_HEIGHT * 0.3)


def recognize(img, templates):
    """Same decision as digit_classifier.classify_digit, plus the details behind it."""
    h, w = img.shape
    if w < NARROW_WIDTH:
        if is_one_shape(img):
            return {"status": "DIGIT", "digit": 1, "method": "narrow rule ('1' shape)"}
        return {"status": "FRAGMENT", "digit": None,
                "method": "narrow rule: narrower than 20 px and bottom-left corner not empty"}

    if templates is None:
        d = classify_digit_by_stats(img)
        return {"status": "DIGIT" if d is not None else "FRAGMENT", "digit": d, "method": "rules (no templates)"}

    vectors, labels, norms = templates
    v = normalize_digit(img)
    dist = norms - 2 * vectors @ v + v @ v
    nearest = np.argsort(dist)[:3]
    digit = int(np.bincount(labels[nearest], minlength=10).argmax())

    best = {d: float(dist[labels == d].min()) for d in range(10) if np.any(labels == d)}
    ranked = sorted(best.items(), key=lambda kv: kv[1])
    d1, dist1 = ranked[0]
    d2, dist2 = ranked[1]

    uncertain = []
    if dist1 > UNCERTAIN_DISTANCE:
        uncertain.append(f"far from all templates ({dist1:.1f} > {UNCERTAIN_DISTANCE})")
    if dist2 < dist1 * UNCERTAIN_MARGIN:
        uncertain.append(f"close to '{d2}' too ({dist2:.1f} vs {dist1:.1f})")

    rules = classify_digit_by_stats(img)
    return {
        "status": "UNCERTAIN" if uncertain else "DIGIT",
        "digit": digit,
        "method": f"templates: nearest '{d1}' {dist1:.1f}, runner-up '{d2}' {dist2:.1f}; rules say {rules}",
        "why": "; ".join(uncertain),
    }


def analyze_cell(cell, axis, templates):
    cell = trim_edges(cell)
    n, _, stats, _ = cv2.connectedComponentsWithStats(cell)   # same call as detect_digit_components

    shapes, dust, accepted = [], 0, []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in stats[i])
        if area < DUST_AREA:
            dust += 1
            continue
        problems = size_problems(w, h)
        if problems:
            if could_be_digit(w, h):
                shapes.append({"box": (x, y, w, h), "status": "REJECTED", "digit": None,
                               "method": "size filter: " + ", ".join(problems)})
            else:
                dust += 1
            continue
        info = recognize(cell[y:y + h, x:x + w], templates)
        info["box"] = (x, y, w, h)
        shapes.append(info)
        accepted.append((x, y, w, h))

    # numbers exactly like the pipeline builds them
    groups = group_digits_into_numbers(accepted, axis.digits_axis, axis.digits_tolerance)
    by_box = {s["box"]: s for s in shapes}
    numbers = []
    for g in groups:
        digits = [by_box[c]["digit"] for c in g]
        kept = [d for d in digits if d is not None]
        value = int("".join(map(str, kept))) if kept else None
        numbers.append({"digits": digits, "value": value})

    return cell, shapes, dust, numbers


# --------------------------------------------------------------------------- #
# One puzzle
# --------------------------------------------------------------------------- #

def inspect_puzzle(path, templates):
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(path)

    off = DebugImages("", enabled=False)
    bin_full, grid = preprocess_image(img, "x", off)
    areas = extract_areas(bin_full, grid, "x", off)

    cells = []
    for axis in (COLUMNS, ROWS):
        area = areas[axis.name]
        lines_img = np.ascontiguousarray(area.T) if axis.transpose else area
        groups, _ = find_grid_lines(lines_img, axis)
        for idx, (left, right) in enumerate(compute_cell_bounds(groups, axis.include_lines)):
            cell = lines_img[:, left:right + 1]
            if axis.transpose:
                cell = np.ascontiguousarray(cell.T)
            cell, shapes, dust, numbers = analyze_cell(cell, axis, templates)
            cells.append({"axis": axis.name, "index": idx, "img": cell,
                          "shapes": shapes, "dust": dust, "numbers": numbers})
    return cells


def cell_problems(c):
    p = []
    if any(n["value"] is None for n in c["numbers"]):
        p.append("EMPTY NUMBER")
    for s in c["shapes"]:
        if s["status"] != "DIGIT":
            p.append(s["status"])
    return sorted(set(p))


def sequence(c):
    return [n["value"] for n in c["numbers"]]


# --------------------------------------------------------------------------- #
# HTML
# --------------------------------------------------------------------------- #

CSS = """
body{font-family:system-ui,sans-serif;margin:20px;background:#f4f4f2;color:#222;max-width:1300px}
h1{font-size:20px}h2{font-size:16px;margin-top:28px}p,li,td{font-size:13px}
table{border-collapse:collapse;margin:6px 0 14px}td,th{border:1px solid #ccc;padding:3px 7px;font-size:12px;text-align:left}
.cell{display:flex;gap:18px;align-items:flex-start;background:#fff;border:1px solid #ddd;padding:10px;margin:10px 0}
.cell img{background:#000;image-rendering:pixelated}
.DIGIT{color:#080}.UNCERTAIN{color:#c80}.FRAGMENT{color:#d00}.REJECTED{color:#a0a}.EMPTY{color:#d00;font-weight:bold}
code{background:#eee;padding:1px 4px}
"""


def cell_image_uri(c, max_side=900, margin=12):
    vis = cv2.cvtColor(c["img"], cv2.COLOR_GRAY2BGR)
    for k, s in enumerate(c["shapes"], start=1):
        x, y, w, h = s["box"]
        cv2.rectangle(vis, (x - 1, y - 1), (x + w, y + h), COLORS[s["status"]], 1)
        cv2.putText(vis, str(k), (x, max(9, y - 2)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, COLORS[s["status"]], 1)

    # crop to the part of the cell that contains the shapes (cells can be 1000+ px long)
    if c["shapes"]:
        x0 = max(0, min(s["box"][0] for s in c["shapes"]) - margin)
        y0 = max(0, min(s["box"][1] for s in c["shapes"]) - margin)
        x1 = max(s["box"][0] + s["box"][2] for s in c["shapes"]) + margin
        y1 = max(s["box"][1] + s["box"][3] for s in c["shapes"]) + margin
        vis = vis[y0:y1, x0:x1]

    scale = min(2.0, max_side / max(vis.shape[:2]))
    vis = cv2.resize(vis, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    ok, buf = cv2.imencode(".png", vis)
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode()


def write_report(path, cells, out_path):
    cols = [sequence(c) for c in cells if c["axis"] == "columns"]
    rows = [sequence(c) for c in cells if c["axis"] == "rows"]
    s_rows = sum(v for seq in rows for v in seq if v is not None)
    s_cols = sum(v for seq in cols for v in seq if v is not None)
    bad = [c for c in cells if cell_problems(c)]

    parts = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(path)}</title>"
             f"<style>{CSS}</style></head><body>",
             f"<h1>{html.escape(path)}</h1>",
             f"<p>{len(cols)} columns, {len(rows)} rows. Sum of rows = {s_rows}, sum of columns = {s_cols} "
             f"(ignoring empty numbers). Cells with something to check: <b>{len(bad)}</b>.</p>",
             "<p>Box colors: <span class='DIGIT'>■ DIGIT</span> · <span class='UNCERTAIN'>■ UNCERTAIN</span> · "
             "<span class='FRAGMENT'>■ FRAGMENT (not a digit)</span> · "
             "<span class='REJECTED'>■ REJECTED by the size filter</span>. Numbers in the image = shape number in the table.</p>"]

    for c in bad:
        name = f"{c['axis'][:-1]} {c['index']}"
        seq = ", ".join("<span class='EMPTY'>None</span>" if v is None else str(v) for v in sequence(c))
        parts.append(f"<h2>{name} &nbsp; → &nbsp; {seq or '(no numbers)'} &nbsp; "
                     f"<small>[{', '.join(cell_problems(c))}]</small></h2>")
        parts.append(f"<div class='cell'><img src='{cell_image_uri(c)}'><div><table>"
                     "<tr><th>#</th><th>x, y</th><th>w × h</th><th>result</th><th>digit</th><th>details</th></tr>")
        for k, s in enumerate(c["shapes"], start=1):
            x, y, w, h = s["box"]
            details = html.escape(s["method"] + (f" — {s['why']}" if s.get("why") else ""))
            digit = "–" if s["digit"] is None else s["digit"]
            parts.append(f"<tr><td>{k}</td><td>{x}, {y}</td><td>{w} × {h}</td>"
                         f"<td class='{s['status']}'>{s['status']}</td><td>{digit}</td><td>{details}</td></tr>")
        parts.append("</table>")
        if c["dust"]:
            parts.append(f"<p>+ {c['dust']} other shape(s) ignored (dust, grid lines, line slivers).</p>")
        nums = ", ".join(f"[{' '.join('·' if d is None else str(d) for d in n['digits'])}] → "
                         f"{'None' if n['value'] is None else n['value']}" for n in c["numbers"])
        parts.append(f"<p>Numbers (digits → value, · = fragment): {html.escape(nums) or '–'}</p></div></div>")

    parts.append("<h2>All sequences</h2><table><tr><th>columns</th><th>rows</th></tr><tr><td><pre>")
    parts.append(html.escape("\n".join(f"{i:3d}: {s}" for i, s in enumerate(cols))))
    parts.append("</pre></td><td><pre>")
    parts.append(html.escape("\n".join(f"{i:3d}: {s}" for i, s in enumerate(rows))))
    parts.append("</pre></td></tr></table></body></html>")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    return {"cells": len(cells), "bad": len(bad), "sums": (s_rows, s_cols),
            "counts": {k: sum(k in cell_problems(c) for c in cells)
                       for k in ("EMPTY NUMBER", "FRAGMENT", "REJECTED", "UNCERTAIN")}}


def write_index(entries):
    parts = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Digit inspection</title>"
             f"<style>{CSS}</style></head><body><h1>Digit inspection</h1>",
             "<p>Numbers = cells affected. Open a puzzle to see every shape.</p><table>"
             "<tr><th>puzzle</th><th>sum rows / cols</th><th>EMPTY NUMBER</th><th>FRAGMENT</th>"
             "<th>REJECTED</th><th>UNCERTAIN</th></tr>"]
    for path, rel, info in entries:
        if isinstance(info, str):
            parts.append(f"<tr><td>{html.escape(path)}</td><td colspan='5' class='FRAGMENT'>"
                         f"{html.escape(info)}</td></tr>")
            continue
        c = info["counts"]
        parts.append(f"<tr><td><a href='{html.escape(rel)}'>{html.escape(path)}</a></td>"
                     f"<td>{info['sums'][0]} / {info['sums'][1]}</td>"
                     f"<td>{c['EMPTY NUMBER']}</td><td>{c['FRAGMENT']}</td><td>{c['REJECTED']}</td>"
                     f"<td>{c['UNCERTAIN']}</td></tr>")
    parts.append("</table></body></html>")
    path = os.path.join(OUT_DIR, "index.html")
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    return path


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def puzzle_tag(path):
    parts = path.replace("\\", "/").split("/")
    parts = parts[parts.index("nonogram") + 1:] if "nonogram" in parts else parts[-4:]
    parts[-1] = os.path.splitext(parts[-1])[0]
    return "_".join(parts)


def paths_from_report(report, status, error_contains):
    paths = []
    with open(report, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\[nonogram/(logi|logiMix)\] (\S+) - (\w+)(.*)$", line.strip())
            if not m:
                continue
            _, path, st, rest = m.groups()
            if st == status and (status != "ERROR" or error_contains in rest):
                paths.append(path)
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--from-report", help="take puzzles from a batch_report.txt")
    parser.add_argument("--status", default="ERROR", help="ERROR or WRONG (with --from-report)")
    parser.add_argument("--error", default="NoneType", help="text the ERROR message must contain")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    paths = list(args.paths)
    if args.from_report:
        paths += paths_from_report(args.from_report, args.status, args.error)
    if args.limit:
        paths = paths[:args.limit]
    if not paths:
        parser.error("no puzzles – give PNG paths or --from-report")

    templates = load_templates()
    print("templates:", "none – using rules" if templates is None else f"{len(templates[1])} loaded")

    entries = []
    for i, path in enumerate(paths, start=1):
        tag = puzzle_tag(path)
        rel = f"{tag}/report.html"
        try:
            info = write_report(path, inspect_puzzle(path, templates), os.path.join(OUT_DIR, rel))
            c = info["counts"]
            print(f"[{i}/{len(paths)}] {path}: empty numbers in {c['EMPTY NUMBER']} cells, fragments {c['FRAGMENT']}, "
                  f"rejected {c['REJECTED']}, uncertain {c['UNCERTAIN']}, sums {info['sums'][0]}/{info['sums'][1]}")
        except Exception as e:
            info = f"{type(e).__name__}: {e}"
            print(f"[{i}/{len(paths)}] {path}: ERROR {info}")
            traceback.print_exc()
        entries.append((path, rel, info))

    print("Saved:", write_index(entries))


if __name__ == "__main__":
    main()