"""
Overall check of all Logi / LogiMix nonograms against the manual table – which puzzles
have at least one feature wrong and are candidates for a rescan / writing them by hand.

Checked features:
    difficulty, filename, height, width     – detected vs manual table
    consistent sequences                    – sum of all row clues == sum of all column clues
                                              (a mismatch = at least one clue number misread)

Writes:
    review/problems.html  – one card per puzzle with a wrong feature:
                            table of the 5 features (✓ / ✗), the whole scan, the stars area
                            with the stars marked + difficulty, the ID with the characters
                            marked + filename, the row clues + height, the column clues + width,
                            row sum </=/> column sum; filter buttons per feature
    review/problems.csv   – the same as a table (failed features, detected and manual values,
                            a suggestion: "rescan / write by hand" for 2+ wrong features or
                            a detection error, otherwise "check")

Uses review/cache.json, crops and nonogram_features_detected.csv from review_gallery
(CACHE_VERSION 4 or newer – it stores the clue sums and the clue area previews).

Usage (from the project root):
    python -m tools.nonogram.problems_gallery --manual logs_and_notes/nonogram_manual_features.csv
    python -m tools.nonogram.problems_gallery --manual ... --detected logs_and_notes/baselines/<name>/nonogram_features_detected.csv
"""

import argparse
import csv
import html
import json
import os
from collections import Counter

from tools.nonogram.compare_features import key, norm_num, norm_text, read_table
from tools.nonogram.difficulty_gallery import annotate_stars
from tools.nonogram.filename_gallery import annotate_id

FEATURES = ("difficulty", "filename", "height", "width", "consistent sequences")


def check(manual, detected, entry):
    """{feature: True / False} for one puzzle."""
    if entry.get("error") or norm_text(detected.get("error")):
        return {f: False for f in FEATURES}
    ok = {
        "difficulty": norm_num(detected.get("difficulty")) == norm_num(manual["difficulty"]),
        "filename": norm_text(detected.get("filename")) == norm_text(manual["filename"]),
        "height": norm_num(detected.get("height")) == norm_num(manual["height"]),
        "width": norm_num(detected.get("width")) == norm_num(manual["width"]),
    }
    rs, cs = entry.get("row_sum"), entry.get("col_sum")
    ok["consistent sequences"] = rs is not None and cs is not None and rs == cs and rs > 0
    return ok


def sums_text(entry):
    rs, cs = entry.get("row_sum"), entry.get("col_sum")
    if rs is None or cs is None:
        return "–"
    sign = "=" if rs == cs else ("<" if rs < cs else ">")
    return f"rows {rs} {sign} {cs} columns"


CSS = """
body{font-family:system-ui,sans-serif;margin:0;background:#1d1f22;color:#ddd}
header{position:sticky;top:0;z-index:5;background:#2a2d31;padding:10px 18px;border-bottom:1px solid #444}
header h1{font-size:17px;margin:0 0 6px}
.f button{background:#3a3e44;color:#ddd;border:1px solid #555;border-radius:4px;padding:3px 9px;margin:2px;cursor:pointer;font-size:13px}
.f button.on{background:#5b7cfa;border-color:#5b7cfa;color:#fff}
.info{font-size:13px;color:#aaa;margin-top:4px}
main{padding:12px 18px 40px}
.card{background:#2a2d31;border:1px solid #3c4046;border-radius:6px;padding:12px;margin-bottom:16px;
      display:grid;grid-template-columns:380px 1fr;gap:16px}
.card h3{margin:0 0 4px;font-size:16px;color:#fff}
.path{font-size:12px;color:#999;margin-bottom:8px;word-break:break-all}
.sug{font-size:13px;font-weight:600;margin:6px 0}
.sug.bad{color:#ff8f8f}.sug.chk{color:#ffd38a}
table.t{border-collapse:collapse;margin:6px 0 10px}
table.t td{padding:3px 10px 3px 0;font-size:14px}
.ok{color:#5fd07a;font-weight:700}.no{color:#ff6b6b;font-weight:700}
.scan img{width:100%;background:#fff;border-radius:3px}
.sec{margin-bottom:12px}
.sec .lbl{font-size:12px;color:#aaa;text-transform:uppercase;letter-spacing:.04em;margin-bottom:3px}
.sec .res{font-size:15px;margin:4px 0;font-family:ui-monospace,monospace}
.img{background:#fff;border-radius:4px;padding:4px;display:inline-block;max-width:100%;overflow:auto}
.img img{max-width:100%;max-height:260px;display:block}
.img.wide img{max-height:200px}
.img.tall img{max-height:640px;max-width:none}
.err{color:#f6b3b3;font-size:13px}
.hidden{display:none}
"""

JS = """
function pick(f){document.querySelectorAll('.card').forEach(c=>c.classList.toggle('hidden',
  f!=='ALL'&&!c.dataset.fails.split('|').includes(f)));
 document.querySelectorAll('.f button').forEach(b=>b.classList.toggle('on',b.dataset.f===f));}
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
    common = sorted(set(manual) & set(detected))

    if not any("row_sum" in cache.get(detected[k].get("path", ""), {}) for k in common):
        print("NOTE: the cache has no clue sums – run review_gallery once more (CACHE_VERSION 4); "
              "'consistent sequences' is shown as wrong for every puzzle until then.")

    fails_count, by_n, rows_out, cards = Counter(), Counter(), [], []
    problems = []
    for k in common:
        m, d = manual[k], detected[k]
        entry = cache.get(d.get("path", ""), {})
        ok = check(m, d, entry)
        failed = [f for f in FEATURES if not ok[f]]
        if not failed:
            continue
        problems.append((k, m, d, entry, ok, failed))
        fails_count.update(failed)
        by_n[len(failed)] += 1

    os.makedirs(os.path.join(args.review, "problems"), exist_ok=True)
    for i, (k, m, d, entry, ok, failed) in enumerate(problems, start=1):
        source, year, month, no = k
        tag = f"{source}_{year}_{month}_{no}"
        error = entry.get("error") or norm_text(d.get("error"))
        rescan = bool(error) or len(failed) >= 2
        suggestion = "rescan / write by hand" if rescan else "check"

        def mark(f):
            return "<span class='ok'>✓</span>" if ok[f] else "<span class='no'>✗</span>"

        def res(f, det, man):
            return f"{mark(f)} detected <b>{html.escape(str(det) if det not in (None, '') else '–')}</b>" + \
                   ("" if ok[f] else f" · manual {html.escape(str(man))}")

        # stars
        stars_html = "<div class='err'>(no stars area)</div>"
        if entry.get("stars"):
            rel = f"problems/{tag}_stars.png"
            if annotate_stars(os.path.join(args.review, entry["stars"]), os.path.join(args.review, rel))[0] is not None:
                stars_html = f"<div class='img'><img loading='lazy' src='{rel}'></div>"
        # ID
        id_html = "<div class='err'>(no ID area)</div>"
        if entry.get("id"):
            rel = f"problems/{tag}_id.png"
            added = os.path.join(args.review, entry["id_added"]) if entry.get("id_added") else None
            if annotate_id(os.path.join(args.review, entry["id"]), os.path.join(args.review, rel),
                           norm_text(m["filename"]) or "", added) is not None:
                id_html = f"<div class='img'><img loading='lazy' src='{rel}'></div>"
        rows_html = (f"<div class='img tall'><img loading='lazy' src='{entry['rows']}'></div>"
                     if entry.get("rows") else "<div class='err'>(no preview – rerun review_gallery)</div>")
        cols_html = (f"<div class='img wide'><img loading='lazy' src='{entry['columns']}'></div>"
                     if entry.get("columns") else "<div class='err'>(no preview – rerun review_gallery)</div>")
        scan = ""
        if entry.get("thumb"):
            original = os.path.relpath(d["path"], args.review).replace("\\", "/")
            scan = (f"<a class='scan' href='{html.escape(original)}' target='_blank'>"
                    f"<img loading='lazy' src='{entry['thumb']}'></a>")

        table = "".join(f"<tr><td>{f}</td><td>{mark(f)}</td></tr>" for f in FEATURES)
        cards.append(
            f"<div class='card' data-fails='{'|'.join(failed)}{'|2+' if len(failed) >= 2 else ''}"
            f"{'|error' if error else ''}'>"
            f"<div><h3>{source} {year}/{int(month):02d} · no. {html.escape(no)}</h3>"
            f"<div class='path'>{html.escape(d.get('path', ''))}</div>"
            f"<div class='sug {'bad' if rescan else 'chk'}'>{suggestion}</div>"
            f"<table class='t'>{table}</table>"
            f"{f'<div class=err>{html.escape(error)}</div>' if error else ''}{scan}</div>"
            f"<div>"
            f"<div class='sec'><div class='lbl'>stars → difficulty</div>{stars_html}"
            f"<div class='res'>{res('difficulty', d.get('difficulty'), m['difficulty'])}</div></div>"
            f"<div class='sec'><div class='lbl'>ID → filename</div>{id_html}"
            f"<div class='res'>{res('filename', d.get('filename'), m['filename'])}</div></div>"
            f"<div class='sec'><div class='lbl'>column clues → width</div>{cols_html}"
            f"<div class='res'>{res('width', d.get('width'), m['width'])}</div></div>"
            f"<div class='sec'><div class='lbl'>row clues → height</div>{rows_html}"
            f"<div class='res'>{res('height', d.get('height'), m['height'])}</div></div>"
            f"<div class='sec'><div class='lbl'>consistent sequences</div>"
            f"<div class='res'>{mark('consistent sequences')} {sums_text(entry)}</div></div>"
            f"</div></div>")
        rows_out.append({
            "source": source, "year": year, "month": month, "puzzle_no": no,
            "failed": ";".join(failed), "n_failed": len(failed), "suggestion": suggestion,
            **{f"{f}_detected": d.get(f, "") for f in ("difficulty", "filename", "height", "width")},
            **{f"{f}_manual": m[f] for f in ("difficulty", "filename", "height", "width")},
            "row_sum": entry.get("row_sum", ""), "col_sum": entry.get("col_sum", ""),
            "error": error or "", "path": d.get("path", ""),
        })
        print(f"\r[{i}/{len(problems)}]", end="", flush=True)
    print()

    total = len(common)
    buttons = [f"<button data-f='ALL' class='on' onclick=\"pick('ALL')\">all ({len(problems)})</button>"]
    buttons += [f"<button data-f='{f}' onclick=\"pick('{f}')\">{f} ({fails_count[f]})</button>" for f in FEATURES]
    buttons.append(f"<button data-f='2+' onclick=\"pick('2+')\">2+ wrong ({sum(n for c, n in by_n.items() if c >= 2)})</button>")
    errors = sum(1 for r in rows_out if r["error"])
    if errors:
        buttons.append(f"<button data-f='error' onclick=\"pick('error')\">detection error ({errors})</button>")
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Nonogram problems</title>"
            f"<style>{CSS}</style><script>{JS}</script></head><body><header>"
            f"<h1>Nonograms with a wrong feature – {len(problems)} of {total} "
            f"({100 * len(problems) / max(1, total):.1f}%)</h1>"
            f"<div class='f'>{''.join(buttons)}</div>"
            f"<div class='info'>✓ / ✗ = detected value equal to the manual table; consistent sequences = sum of "
            f"row clues equals sum of column clues. Suggestion: 2+ wrong features or a detection error → rescan / "
            f"write by hand. Click a scan to open the original.</div></header>"
            f"<main>{''.join(cards)}</main></body></html>")
    out_html = os.path.join(args.review, "problems.html")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(page)

    out_csv = os.path.join(args.review, "problems.csv")
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        fields = list(rows_out[0].keys()) if rows_out else ["source"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows_out)

    print(f"Compared: {total}, with a wrong feature: {len(problems)} ({100 * len(problems) / max(1, total):.1f}%)")
    for f in FEATURES:
        print(f"  {f:22}: {fails_count[f]:4}  ({100 * fails_count[f] / max(1, total):.2f}%)")
    print("  by number of wrong features:", ", ".join(f"{n}: {c}" for n, c in sorted(by_n.items())))
    print(f"  rescan / write by hand: {sum(1 for r in rows_out if r['suggestion'] != 'check')}")
    print("Saved:", out_html)
    print("Saved:", out_csv)


if __name__ == "__main__":
    main()
