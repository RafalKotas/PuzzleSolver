"""
Gallery of nonograms whose difficulty was detected wrong.

Compares the manual table with the detected values (like compare_features.py),
takes the puzzles where difficulty differs and shows them on review/difficulty.html:
  - the stars area as the pipeline sees it (find_star_boxes):
        green = counted as a star (merged from N pieces if broken),
        red   = left after merging, but not a star (size or shape),
        grey  = dropped as noise,
  - manual vs detected difficulty and the box sizes,
  - the whole scan (click = original in full size).
At the top: counts per "manual -> detected" pair.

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
from processors.nonogram.logi.ocr_misc import NOISE_MAX, NOISE_MIN, STAR_MAX, STAR_MIN, STAR_MIN_ASPECT, find_star_boxes



def annotate_stars(crop_path, out_path):
    """
        Draws what find_star_boxes (the pipeline's star detection) sees:
            green – counted as a star (label: w×h, and "N pcs" if merged from N pieces),
            red   – left after merging, but without a star's size,
            grey  – dropped as noise (too thin / too small / too big).
        Returns (stars, rejected) as lists of "w×h" labels.
    """
    paper = cv2.imread(crop_path, cv2.IMREAD_GRAYSCALE)
    if paper is None:
        return None, None
    binary = 255 - paper                       # crops are saved as black ink on white
    stars, rejected, dropped = find_star_boxes(binary)

    vis = cv2.cvtColor(paper, cv2.COLOR_GRAY2BGR)
    for b in dropped:
        cv2.rectangle(vis, (b.x, b.y), (b.x_max, b.y_max), (170, 170, 170), 1)

    def label(b):
        return f"{b.w}x{b.h}" + (f" {b.pieces}pcs" if b.pieces > 1 else "")

    for boxes, color in ((rejected, (0, 0, 230)), (stars, (0, 170, 0))):
        for b in boxes:
            cv2.rectangle(vis, (b.x, b.y), (b.x_max, b.y_max), color, 2)
            cv2.putText(vis, label(b), (b.x, max(12, b.y - 4)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cv2.imwrite(out_path, vis)
    return [label(b) for b in stars], [label(b) for b in rejected]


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
                stars_html = f"<div class='stars'><img loading='lazy' src='{out_rel}'></div>"
                sizes_html = (f"<div class='sizes'>stars: {', '.join(counted) or '–'}<br>"
                              f"rejected: {', '.join(rejected) or '–'}</div>")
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

    size_info = (f"Green = star ({STAR_MIN}–{STAR_MAX} px, shorter/longer side ≥ {STAR_MIN_ASPECT}, "
                 f"'N pcs' = merged from N overlapping pieces), "
                 f"red = left after merging but not a star (size or shape), grey = dropped as noise "
                 f"(&lt;{NOISE_MIN} or &gt;{NOISE_MAX} px).")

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
