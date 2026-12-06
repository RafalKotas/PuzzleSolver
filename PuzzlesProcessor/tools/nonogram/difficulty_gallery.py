"""
Gallery of nonograms whose difficulty was detected wrong.

Compares the manual table with the detected values (like compare_features.py),
takes the puzzles where difficulty differs and shows them on review/difficulty.html:
  - the stars area with EVERY connected component boxed:
        green  = counted as a star (width and height in [min_size, max_size]),
        red    = big enough to matter (>= 20 px) but rejected, with its size w×h,
  - manual vs detected difficulty and the sizes of all components >= 20 px,
  - the whole scan (click = original in full size).
At the top: counts per "manual -> detected" pair and the size range of the
counted stars across all puzzles, to help choose better size limits.

Uses review/cache.json and review/crops/*_stars.png written by review_gallery.py
(run that first). Writes only into review/difficulty/ and review/difficulty.html.

Usage (from the PuzzlesProcessor folder):
    python -m tools.nonogram.difficulty_gallery --manual logs_and_notes/nonogram_manual_features.csv
"""

import argparse
import html
import json
import os
from collections import Counter

import cv2

from tools.nonogram.compare_features import key, norm_num, read_table
from processors.common.components import find_components

MIN_SIZE, MAX_SIZE = 80, 155       # same limits as detect_difficulty_from_stars
SHOW_MIN = 20                      # smaller components are noise, not drawn in red


def annotate_stars(crop_path, out_path):
    """
        Draws boxes around components of the stars area.
        Returns (counted sizes, rejected sizes) as lists of (w, h).
    """
    paper = cv2.imread(crop_path, cv2.IMREAD_GRAYSCALE)
    if paper is None:
        return None, None
    binary = 255 - paper                       # crops are saved as black ink on white
    components, _ = find_components(binary)

    vis = cv2.cvtColor(paper, cv2.COLOR_GRAY2BGR)
    counted, rejected = [], []
    for c in components:
        is_star = MIN_SIZE <= c.w <= MAX_SIZE and MIN_SIZE <= c.h <= MAX_SIZE
        if not is_star and max(c.w, c.h) < SHOW_MIN:
            continue
        color = (0, 170, 0) if is_star else (0, 0, 230)
        (counted if is_star else rejected).append((c.w, c.h))
        cv2.rectangle(vis, (c.x, c.y), (c.x_max, c.y_max), color, 2)
        cv2.putText(vis, f"{c.w}x{c.h}", (c.x, max(12, c.y - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cv2.imwrite(out_path, vis)
    return counted, rejected


CSS = """
body{font-family:system-ui,sans-serif;margin:0;background:#1d1f22;color:#ddd}
header{position:sticky;top:0;z-index:5;background:#2a2d31;padding:10px 18px;border-bottom:1px solid #444}
header h1{font-size:17px;margin:0 0 6px}
.pairs button{background:#3a3e44;color:#ddd;border:1px solid #555;border-radius:4px;padding:3px 9px;margin:2px;cursor:pointer;font-size:13px}
.pairs button.on{background:#5b7cfa;border-color:#5b7cfa;color:#fff}
.info{font-size:13px;color:#aaa;margin-top:4px}
main{padding:12px 18px 40px;display:flex;flex-wrap:wrap;gap:14px}
.card{background:#2a2d31;border:1px solid #3c4046;border-radius:6px;padding:10px;width:520px}
.card h3{margin:0 0 6px;font-size:15px;color:#fff}
.diff{font-size:14px;margin-bottom:6px}.diff b{color:#fff}.bad{color:#ff8f8f}
.stars{background:#fff;border-radius:4px;text-align:center;padding:4px}
.stars img{max-width:100%;max-height:260px}
.sizes{font-size:12px;color:#9fd3ff;margin:6px 0;word-break:break-word}
.err{font-size:12px;color:#f6b3b3}
.thumb img{width:100%;max-height:320px;object-fit:contain;margin-top:6px;border-radius:3px;background:#fff}
.hidden{display:none}
"""

JS = """
function pick(p){document.querySelectorAll('.card').forEach(c=>c.classList.toggle('hidden',p!=='ALL'&&c.dataset.pair!==p));
document.querySelectorAll('.pairs button').forEach(b=>b.classList.toggle('on',b.dataset.p===p));}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", required=True)
    parser.add_argument("--detected", default=os.path.join("review", "nonogram_features_detected.csv"))
    parser.add_argument("--review", default="review", help="folder written by review_gallery.py")
    args = parser.parse_args()

    with open(os.path.join(args.review, "cache.json"), encoding="utf-8") as f:
        cache = json.load(f)
    manual = {key(r["source"], r["year"], r["month"], r["puzzle_no"]): r
              for r in read_table(args.manual, ",") if r.get("source")}
    detected = {key(r["source"], r["year"], r["month"], r["puzzle_no"]): r
                for r in read_table(args.detected, ",") if r.get("source")}

    # Sizes of counted stars over ALL puzzles (from their crops) – shows the real size range
    all_star_sizes = []
    wrong = []
    for k in sorted(set(manual) & set(detected)):
        m, d = manual[k], detected[k]
        entry = cache.get(d.get("path", ""), {})
        mv, dv = norm_num(m["difficulty"]), norm_num(d.get("difficulty"))
        if mv == dv:
            continue
        wrong.append((k, m, d, entry, mv, dv))

    cards, pairs = [], Counter()
    for i, (k, m, d, entry, mv, dv) in enumerate(wrong, start=1):
        source, year, month, no = k
        pair = f"{mv} → {dv or 'none'}"
        pairs[pair] += 1
        tag = f"{source}_{year}_{month}_{no}"

        stars_html, sizes_html = "<div class='err'>(no stars area – detection failed)</div>", ""
        if entry.get("stars"):
            out_rel = f"difficulty/{tag}.png"
            counted, rejected = annotate_stars(os.path.join(args.review, entry["stars"]),
                                               os.path.join(args.review, out_rel))
            if counted is not None:
                all_star_sizes.extend(counted)
                stars_html = f"<div class='stars'><img loading='lazy' src='{out_rel}'></div>"
                fmt = lambda s: ", ".join(f"{w}×{h}" for w, h in s) or "–"
                sizes_html = (f"<div class='sizes'>counted: {fmt(counted)}<br>"
                              f"rejected (≥{SHOW_MIN}px): {fmt(rejected)}</div>")
        err = f"<div class='err'>{html.escape(entry['error'])}</div>" if entry.get("error") else ""
        thumb = ""
        if entry.get("thumb"):
            original = os.path.relpath(d["path"], args.review).replace("\\", "/")
            thumb = (f"<a class='thumb' href='{html.escape(original)}' target='_blank'>"
                     f"<img loading='lazy' src='{entry['thumb']}'></a>")
        cards.append(
            f"<div class='card' data-pair='{html.escape(pair)}'>"
            f"<h3>{source} {year}/{int(month):02d} · no. {html.escape(no)}</h3>"
            f"<div class='diff'>manual <b>{mv}</b> · detected <b class='bad'>{dv or 'none'}</b> · "
            f"{html.escape(d.get('filename') or '')}</div>"
            f"{stars_html}{sizes_html}{err}{thumb}</div>")
        print(f"\r[{i}/{len(wrong)}]", end="", flush=True)
    print()

    if all_star_sizes:
        ws, hs = [s[0] for s in all_star_sizes], [s[1] for s in all_star_sizes]
        size_info = (f"Counted stars in these puzzles: width {min(ws)}–{max(ws)}, height {min(hs)}–{max(hs)} px "
                     f"(limits {MIN_SIZE}–{MAX_SIZE}). Green = counted, red = rejected component with its size.")
    else:
        size_info = f"Limits {MIN_SIZE}–{MAX_SIZE} px. Green = counted, red = rejected component with its size."

    buttons = [f"<button data-p='ALL' class='on' onclick=\"pick('ALL')\">all ({len(wrong)})</button>"]
    buttons += [f"<button data-p='{html.escape(p)}' onclick=\"pick('{html.escape(p)}')\">{html.escape(p)} ({n})</button>"
                for p, n in sorted(pairs.items(), key=lambda x: -x[1])]
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Wrong difficulty</title>"
            f"<style>{CSS}</style><script>{JS}</script></head><body><header>"
            f"<h1>Wrong difficulty – {len(wrong)} nonograms (manual → detected)</h1>"
            f"<div class='pairs'>{''.join(buttons)}</div><div class='info'>{size_info}</div></header>"
            f"<main>{''.join(cards)}</main></body></html>")
    out = os.path.join(args.review, "difficulty.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("pairs:", ", ".join(f"{p}: {n}" for p, n in pairs.most_common()))
    print("Saved:", out)


if __name__ == "__main__":
    main()
