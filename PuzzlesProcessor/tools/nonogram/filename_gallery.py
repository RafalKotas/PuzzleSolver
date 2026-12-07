"""
Gallery of nonograms whose filename (puzzle ID, e.g. 'o11539') was read wrong.

Compares the manual table with the detected values (like compare_features.py) and
writes review/filename.html with two groups (buttons at the top):
  - wrong length      – a different number of characters (a wrong piece of the image
                        was read, characters merged / split, dust read as a character…),
                        sub-groups by "manual length → detected length",
  - wrong characters  – same length, some characters differ.

Each card shows the ID area as the pipeline sees it (read_characters):
    box + recognized character above it,
        green = same as the manual character at that position,
        red   = different (or no manual character at that position),
    blue pixels = added to the characters by grow_id_area (up to 15 px up / down),
    grey thin boxes = components dropped as dust (< 20 px),
    below each box: its size in real px (width x height) and – for touching characters –
    how many characters it holds by its width (x2, x3; "?" = estimated) – such a box gets blue
    vertical lines every width / count px (where it would be split), how it was decided (rule = holes / width, tmpl = templates, o = by height;
    "+o" = the "o" was not found and was added in front) and the
    two best templates (all digits) with their MSE in % (lower = more similar),
    under the image: the reason of every decision (e.g. "rule: 1 hole 76% high"),
the manual and detected filename with differing characters marked, and the whole scan.

Uses review/cache.json, review/crops/*_id.png and *_id_added.png from review_gallery
(run it first).
Writes only into review/filename/ and review/filename.html.

Usage (from the project root):
    python -m tools.nonogram.filename_gallery --manual logs_and_notes/nonogram_manual_features.csv
    python -m tools.nonogram.filename_gallery --manual ... --detected logs_and_notes/baselines/<name>/nonogram_features_detected.csv
"""

import argparse
import html
import json
import os
from collections import Counter

import cv2
import numpy as np

from processors.common.components import find_components
from processors.common.ocr_board_common import compute_mse
from processors.nonogram.logi.ocr_filename import (TEMPLATES_DIR, crop_box, find_character_boxes,
                                                   count_characters, explain_characters, load_templates,
                                                   normalize_characters)
from tools.nonogram.compare_features import key, norm_text, read_table

SCALE = 3          # ID crops are small – show them enlarged
PAD_TOP = 34       # room for the labels above the boxes (after scaling)
PAD_BOTTOM = 86    # room for the size, the method and the two best template scores
DUST = 20          # same as min_size in find_character_boxes


def best_templates(binary, top=2):
    """
        For every character box: the `top` templates with the lowest MSE, computed exactly
        like ocr_single_char (normalized character resized to each template).
        MSE is shown as % of the maximum (255²) – lower = more similar.
        Returns a list (per box) of [(char, score_percent), ...].
    """
    templates = load_templates(TEMPLATES_DIR)
    chars = normalize_characters([crop_box(binary, b) for b in find_character_boxes(binary)])
    result = []
    for c in chars:
        scores = []
        for ch, tmpl in templates:
            resized = cv2.resize(c, (tmpl.shape[1], tmpl.shape[0]), interpolation=cv2.INTER_AREA)
            scores.append((ch, 100 * compute_mse(resized, tmpl) / 255 ** 2))
        result.append(sorted(scores, key=lambda t: t[1])[:top])
    return result


def annotate_id(crop_path, out_path, manual, added_path=None):
    """
        Draws the characters read by the pipeline on the ID crop.
        Returns the list of recognized characters (None if the crop is missing).
    """
    paper = cv2.imread(crop_path, cv2.IMREAD_GRAYSCALE)
    if paper is None:
        return None
    binary = 255 - paper                                   # crops: black ink on white
    chars = explain_characters(binary)          # (box, char, method)

    vis = cv2.cvtColor(paper, cv2.COLOR_GRAY2BGR)
    added = cv2.imread(added_path, cv2.IMREAD_GRAYSCALE) if added_path else None
    if added is not None and added.shape == paper.shape:
        vis[added > 0] = (230, 120, 0)                     # pixels added by grow_id_area: blue
    vis = cv2.resize(vis, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST)
    vis = cv2.copyMakeBorder(vis, PAD_TOP, PAD_BOTTOM, 4, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    off = np.array([4, PAD_TOP])

    def rect(x0, y0, x1, y1, color, thickness):
        p0 = tuple(int(v) for v in np.array([x0, y0]) * SCALE + off)
        p1 = tuple(int(v) for v in np.array([x1 + 1, y1 + 1]) * SCALE + off - 1)
        cv2.rectangle(vis, p0, p1, color, thickness)
        return p0

    components, _ = find_components(binary)
    for c in components:
        if c.area < DUST:
            rect(c.x, c.y, c.x_max, c.y_max, (170, 170, 170), 1)

    scores = best_templates(binary)
    h_vis = vis.shape[0]
    drawn = [(box, char, method) for box, char, method in chars if box is not None]
    if len(drawn) < len(chars):        # "o" not found in the image, added in front by the code
        cv2.putText(vis, "+o", (4, h_vis - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 255), 2, cv2.LINE_AA)
    offset = len(chars) - len(drawn)   # position in the filename = position in `drawn` + offset
    for i, (box, char, method) in enumerate(drawn):
        pos = i + offset
        ok = pos < len(manual) and manual[pos] == char
        color = (0, 160, 0) if ok else (0, 0, 230)
        x, _ = rect(*box, color, 2)
        cv2.putText(vis, char or "?", (x, PAD_TOP - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2, cv2.LINE_AA)
        # size of the box in real px (width x height), before the 3x enlargement,
        # and how many characters it holds by its width (x2, x3 = touching characters;
        # "?" = width outside the ranges, count estimated)
        count, how = count_characters(box)
        if count > 1:
            # where the box would be split: every width / count px a vertical line
            # (gallery only for now – the pipeline still reads the box as one character)
            bw = box[2] - box[0] + 1
            for k in range(1, count):
                cut = box[0] + k * bw / count                    # in real px
                cx = int(round(cut * SCALE + off[0]))
                y_top = int(box[1] * SCALE + off[1]) - 4
                y_bot = int((box[3] + 1) * SCALE + off[1]) + 4
                cv2.line(vis, (cx, y_top), (cx, y_bot), (230, 120, 0), 2)    # blue (BGR)
        size = f"{box[2] - box[0] + 1}x{box[3] - box[1] + 1}"
        if count > 1 or how == "estimated":
            size += f" x{count}" + ("?" if how == "estimated" else "")
        cv2.putText(vis, size, (x, h_vis - PAD_BOTTOM + 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
        # how it was decided: rule (holes / width) / templates / "o" by its height
        kind = "rule" if method.startswith("rule") else ("o" if method.startswith("o ") else "tmpl")
        cv2.putText(vis, kind, (x, h_vis - PAD_BOTTOM + 36), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (200, 80, 160) if kind == "rule" else (90, 90, 90), 1, cv2.LINE_AA)
        # the two best templates (all digits) with their MSE (%) – how close the second choice was
        for line, (ch, sc) in enumerate(scores[i] if i < len(scores) else []):
            cv2.putText(vis, f"{ch} {sc:.1f}", (x, h_vis - PAD_BOTTOM + 56 + 18 * line),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (90, 90, 90), 1, cv2.LINE_AA)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cv2.imwrite(out_path, vis)
    return [c for _, c, _ in chars], [m for _, _, m in chars]


def marked(text, other):
    """HTML of `text` with characters different from `other` (same position) marked."""
    out = []
    for i, ch in enumerate(text):
        same = i < len(other) and other[i] == ch
        out.append(html.escape(ch) if same else f"<span class='bad'>{html.escape(ch)}</span>")
    return "".join(out)


CSS = """
body{font-family:system-ui,sans-serif;margin:0;background:#1d1f22;color:#ddd}
header{position:sticky;top:0;z-index:5;background:#2a2d31;padding:10px 18px;border-bottom:1px solid #444}
header h1{font-size:17px;margin:0 0 6px}
.f button{background:#3a3e44;color:#ddd;border:1px solid #555;border-radius:4px;padding:3px 9px;margin:2px;cursor:pointer;font-size:13px}
.f button.on{background:#5b7cfa;border-color:#5b7cfa;color:#fff}
.f .lbl{font-size:12px;color:#999;margin-right:4px}
.info{font-size:13px;color:#aaa;margin-top:4px}
main{padding:12px 18px 40px;display:flex;flex-wrap:wrap;gap:14px}
.card{background:#2a2d31;border:1px solid #3c4046;border-radius:6px;padding:10px;width:560px}
.card h3{margin:0 0 6px;font-size:15px;color:#fff}
.names{font-family:ui-monospace,monospace;font-size:16px;margin:4px 0 8px;line-height:1.5}
.names .k{display:inline-block;width:80px;color:#999;font-family:system-ui,sans-serif;font-size:13px}
.bad{color:#ff7b7b;font-weight:700;text-decoration:underline}
.tag{font-size:12px;color:#ffd38a}
.idimg{background:#fff;border-radius:4px;padding:4px;text-align:center;overflow-x:auto}
.idimg img{max-width:100%}
.err{font-size:12px;color:#f6b3b3}
.methods{font-size:11px;color:#9fb3c8;margin-top:4px;line-height:1.5}
.thumb img{width:100%;max-height:340px;object-fit:contain;margin-top:6px;border-radius:3px;background:#fff}
.hidden{display:none}
"""

JS = """
let group='ALL', sub='ALL';
function apply(){document.querySelectorAll('.card').forEach(c=>c.classList.toggle('hidden',
  (group!=='ALL'&&c.dataset.group!==group)||(sub!=='ALL'&&c.dataset.sub!==sub)));
 document.querySelectorAll('.f button').forEach(b=>b.classList.toggle('on',
  (b.dataset.g!==undefined&&b.dataset.g===group)||(b.dataset.s!==undefined&&b.dataset.s===sub)));}
function pickG(g){group=g;sub='ALL';apply();}
function pickS(s){sub=s;apply();}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", required=True)
    parser.add_argument("--detected", default=os.path.join("review", "nonogram_features_detected.csv"))
    parser.add_argument("--review", default="review", help="folder written by review_gallery")
    args = parser.parse_args()

    with open(os.path.join(args.review, "cache.json"), encoding="utf-8") as f:
        cache = json.load(f)
    manual = {key(r["source"], r["year"], r["month"], r["puzzle_no"]): r
              for r in read_table(args.manual, ",") if r.get("source")}
    detected = {key(r["source"], r["year"], r["month"], r["puzzle_no"]): r
                for r in read_table(args.detected, ",") if r.get("source")}

    wrong = []
    for k in sorted(set(manual) & set(detected)):
        mv, dv = norm_text(manual[k]["filename"]) or "", norm_text(detected[k].get("filename")) or ""
        if mv != dv:
            wrong.append((k, mv, dv))

    cards, groups, subs = [], Counter(), Counter()
    for i, (k, mv, dv) in enumerate(wrong, start=1):
        source, year, month, no = k
        d = detected[k]
        entry = cache.get(d.get("path", ""), {})
        if len(mv) != len(dv):
            group, sub = "wrong length", f"{len(mv)} → {len(dv)}"
        else:
            group, sub = "wrong characters", f"{sum(a != b for a, b in zip(mv, dv))} char(s)"
        groups[group] += 1
        subs[sub] += 1
        tag = f"{source}_{year}_{month}_{no}"

        id_html, now_note = "<div class='err'>(no ID area – detection failed)</div>", ""
        if entry.get("id"):
            out_rel = f"filename/{tag}.png"
            added = os.path.join(args.review, entry["id_added"]) if entry.get("id_added") else None
            res = annotate_id(os.path.join(args.review, entry["id"]), os.path.join(args.review, out_rel), mv, added)
            now, methods = res if res is not None else (None, [])
            if now is not None:
                id_html = f"<div class='idimg'><img loading='lazy' src='{out_rel}'></div>"
                if "".join(now) != dv:   # current code reads it differently than the CSV
                    now_note = (f"<div class='tag'>current code reads: {html.escape(''.join(now))} "
                                f"(the CSV is from an older run)</div>")
                id_html += ("<div class='methods'>" + " · ".join(
                    f"{html.escape(c)}: {html.escape(m)}" for c, m in zip(now, methods)) + "</div>")
        err = f"<div class='err'>{html.escape(entry['error'])}</div>" if entry.get("error") else ""
        thumb = ""
        if entry.get("thumb"):
            original = os.path.relpath(d["path"], args.review).replace("\\", "/")
            thumb = (f"<a class='thumb' href='{html.escape(original)}' target='_blank'>"
                     f"<img loading='lazy' src='{entry['thumb']}'></a>")
        cards.append(
            f"<div class='card' data-group='{group}' data-sub='{html.escape(sub)}'>"
            f"<h3>{source} {year}/{int(month):02d} · no. {html.escape(no)}</h3>"
            f"<div class='tag'>{group} · {html.escape(sub)}</div>"
            f"<div class='names'><span class='k'>manual</span>{html.escape(mv)}<br>"
            f"<span class='k'>detected</span>{marked(dv, mv) or '–'}</div>"
            f"{now_note}{id_html}{err}{thumb}</div>")
        print(f"\r[{i}/{len(wrong)}]", end="", flush=True)
    print()

    g_buttons = [f"<button data-g='ALL' class='on' onclick=\"pickG('ALL')\">all ({len(wrong)})</button>"]
    g_buttons += [f"<button data-g='{g}' onclick=\"pickG('{g}')\">{g} ({n})</button>"
                  for g, n in sorted(groups.items())]
    s_buttons = [f"<button data-s='{html.escape(s)}' onclick=\"pickS('{html.escape(s)}')\">{html.escape(s)} ({n})</button>"
                 for s, n in sorted(subs.items())]
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Wrong filename</title>"
            f"<style>{CSS}</style><script>{JS}</script></head><body><header>"
            f"<h1>Wrong filename – {len(wrong)} nonograms</h1>"
            f"<div class='f'><span class='lbl'>group:</span>{''.join(g_buttons)}</div>"
            f"<div class='f'><span class='lbl'>detail:</span>{''.join(s_buttons)}</div>"
            f"<div class='info'>Box + character above = what the pipeline read (green = same as manual at that "
            f"position, red = different); blue pixels = added to the characters by grow_id_area; "
            f"grey thin boxes = dust (&lt; {DUST} px, ignored); below each box: size in real px (w×h) "
            f"and x2 / x3 = touching characters by the width (? = width outside the ranges, estimated) – "
            f"blue vertical lines = where such a box would be split (every width / count px), "
            f"rule (holes / width) / tmpl (templates) / o (by height) "
            f"and the two best templates with MSE in % (lower = more similar). "
            f"Detail: wrong length = manual length → detected length; wrong characters = how many differ.</div>"
            f"</header><main>{''.join(cards)}</main></body></html>")
    out = os.path.join(args.review, "filename.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("groups:", ", ".join(f"{g}: {n}" for g, n in groups.most_common()))
    print("details:", ", ".join(f"{s}: {n}" for s, n in subs.most_common()))
    print("Saved:", out)


if __name__ == "__main__":
    main()
