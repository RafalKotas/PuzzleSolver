"""
Recognition accuracy of Piramids (logiMix) puzzles: detected values vs the manual table.

Checked features (detected == manual): difficulty, filename, height, width.
A pipeline error counts as wrong everywhere. Only puzzles present in both tables are
compared, so a sample (collect_features --sample 30) gives percentages over those 30.
The clue digits around the grid are in the detected CSV, but not compared (no manual values yet).

Manual table: logs_and_notes/piramids_manual_features.csv
    source,year,month,puzzle_no,difficulty,filename,height,width,unique
    logiMix,2022,06,8_1,1,p04974,4,4,Y
Detected values: review/piramids/piramids_features_detected.csv (collect_features.py).

Writes (by default into review/piramids/):
    features_report.txt   summary with percentages + wrong puzzles per feature
    problems.html         one card per puzzle with a wrong feature: ✓/✗ table, the puzzle with
                          everything that was read drawn on it, stars and filename crops,
                          the clue digits as text; filter buttons per feature
    problems.csv          the same as a table

Usage (from the project root):
    python -m tools.piramids.compare_features --manual logs_and_notes/piramids_manual_features.csv
"""

import argparse
import csv
import html
import json
import os
from collections import Counter

from tools.architect.compare_features import (CSS, JS, diff_positions, label, load_detected, load_manual,
                                              norm_num, norm_text, sort_key)

REVIEW = os.path.join("review", "piramids")
DETECTED = os.path.join(REVIEW, "piramids_features_detected.csv")
FEATURES = ("difficulty", "filename", "height", "width")


def check(m, d):
    if norm_text(d.get("error")):
        return {f: False for f in FEATURES}
    ok = {"filename": norm_text(d.get("filename")) == norm_text(m["filename"])}
    for f in ("difficulty", "height", "width"):
        ok[f] = norm_num(d.get(f)) == norm_num(m[f])
    return ok


def write_report(path, args, manual, detected, common, results):
    total = len(common)
    pct = lambda n: f"{100 * n / total:5.1f}%" if total else "   -"
    wrong = {f: [k for k in common if not results[k][f]] for f in FEATURES}
    errors = [k for k in common if norm_text(detected[k].get("error"))]
    any_wrong = [k for k in common if not all(results[k].values())]

    lines = [f"Manual table : {args.manual} ({len(manual)} rows)",
             f"Detected     : {args.detected} ({len(detected)} rows)",
             f"Compared     : {total} puzzles (in both tables)", "",
             "SUMMARY (wrong / compared)"]
    for f in FEATURES:
        lines.append(f"  {f:34}: {len(wrong[f]):4}  ({pct(len(wrong[f]))})")
    lines.append(f"  {'pipeline errors':34}: {len(errors):4}  ({pct(len(errors))})  - counted as wrong everywhere")
    lines.append(f"  {'puzzles with any feature wrong':34}: {len(any_wrong):4}  ({pct(len(any_wrong))})")

    confusions = Counter()
    for i, f in enumerate(FEATURES, start=1):
        lines += ["", "=" * 78, f"{i}. {f.upper()} WRONG - {len(wrong[f])} ({pct(len(wrong[f])).strip()})", "=" * 78]
        for k in wrong[f]:
            m, d = manual[k][f], detected[k].get(f) or "(none)"
            line = f"{label(k):30} manual {m or '-':>7}   detected {d:>7}"
            if f == "filename":
                mf, df = norm_text(manual[k]["filename"]), norm_text(detected[k].get("filename"))
                if mf and df and len(mf) == len(df):
                    pos = diff_positions(mf, df)
                    confusions.update(p.split(":", 1)[1] for p in pos)
                    line += "   " + ", ".join(pos)
                else:
                    line += "   wrong length"
            lines.append(line)
        if not wrong[f]:
            lines.append("(none)")

    lines += ["", "=" * 78, "FILENAME CHARACTER CONFUSIONS (manual -> detected, same length only)", "=" * 78]
    lines += [f"  {c}: {n}" for c, n in confusions.most_common()] or ["(none)"]
    lines += ["", "=" * 78, f"PIPELINE ERRORS - {len(errors)}", "=" * 78]
    lines += [f"{label(k):30} {detected[k]['error']}" for k in errors] or ["(none)"]

    only_d = sorted(set(detected) - set(manual), key=sort_key)
    lines += ["", f"ONLY IN THE DETECTED TABLE (not in the manual table): {len(only_d)}"]
    lines += [f"  {label(k)}" for k in only_d]
    lines += ["", f"Manual rows without a detected scan (not processed / no scan): {len(set(manual) - set(detected))}"]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return lines


def card(k, m, d, entry, ok, failed, review_dir):
    e = html.escape
    mark = lambda f: "<span class='ok'>✓</span>" if ok[f] else "<span class='no'>✗</span>"
    rows = "".join(f"<tr><td>{mark(f)}</td><td>{f}</td><td class='v'>detected <b>{e(d.get(f) or '–')}</b>"
                   + ("" if ok[f] else f" · manual {e(m[f] or '–')}") + "</td></tr>" for f in FEATURES)
    images = entry.get("images") or {}

    def img(name, cls):
        rel = images.get(name)
        return f"<div class='img {cls}'><img loading='lazy' src='{e(rel)}'></div>" if rel else \
               "<div class='err'>(no image)</div>"

    clues = entry.get("clues") or {}
    clue_txt = "\n".join(f"{side:6} {clues.get(side) or '–'}" for side in ("top", "bottom", "left", "right"))
    original = os.path.relpath(d.get("path", ""), review_dir).replace("\\", "/")
    error = norm_text(d.get("error"))
    return (f"<div class='card' data-fails='{'|'.join(failed)}{'|2+' if len(failed) >= 2 else ''}"
            f"{'|error' if error else ''}'>"
            f"<div><h3>{e(label(k))}</h3>"
            f"<div class='path'><a href='{e(original)}' target='_blank' style='color:#9ab'>{e(d.get('path', ''))}</a></div>"
            f"<table class='t'>{rows}</table>"
            + (f"<div class='err'>{e(error)}</div>" if error else "")
            + f"<div class='lbl'>grid cells: {e(d.get('cells') or '–')} "
            f"(detected {e(d.get('cells_detected') or '–')})</div>"
            f"<div class='lbl'>clues (. = no digit)</div><pre>{e(clue_txt)}</pre>"
            f"<div class='lbl'>stars → difficulty</div>{img('stars', 'small')}"
            f"<div class='lbl'>ID → filename</div>{img('id', 'small')}</div>"
            f"<div><div class='lbl'>puzzle: cells green (computed orange), clues blue + value red, stars yellow, "
            f"filename magenta</div>{img('board', 'board')}</div></div>")


def write_gallery(path, common, manual, detected, cache, results, review_dir):
    problems = [k for k in common if not all(results[k].values())]
    counts = Counter(f for k in problems for f in FEATURES if not results[k][f])
    cards = [card(k, manual[k], detected[k], cache.get(detected[k].get("path", ""), {}), results[k],
                  [f for f in FEATURES if not results[k][f]], review_dir) for k in problems]
    two_plus = sum(1 for k in problems if sum(not v for v in results[k].values()) >= 2)
    buttons = [f"<button data-f='ALL' class='on' onclick=\"pick('ALL')\">all ({len(problems)})</button>"]
    buttons += [f"<button data-f='{f}' onclick=\"pick('{f}')\">{f} ({counts[f]})</button>" for f in FEATURES]
    buttons.append(f"<button data-f='2+' onclick=\"pick('2+')\">2+ wrong ({two_plus})</button>")
    total = len(common)
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Piramids problems</title>"
            f"<style>{CSS}</style><script>{JS}</script></head><body><header>"
            f"<h1>Piramids puzzles with a wrong feature – {len(problems)} of {total} "
            f"({100 * len(problems) / max(1, total):.1f}%)</h1>"
            f"<div class='f'>{''.join(buttons)}</div>"
            f"<div class='info'>difficulty / filename / height / width: detected vs the manual table. "
            f"Click the path to open the original scan.</div></header>"
            f"<main>{''.join(cards) or '<p>No problems.</p>'}</main></body></html>")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    return problems


def write_problems_csv(path, problems, manual, detected, results):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "year", "month", "puzzle_no", "failed", "n_failed",
                    *[f"{c}_{s}" for c in FEATURES for s in ("detected", "manual")], "error", "path"])
        for k in problems:
            m, d = manual[k], detected[k]
            failed = [f for f in FEATURES if not results[k][f]]
            w.writerow([*k, ";".join(failed), len(failed), *[v for c in FEATURES for v in (d.get(c, ""), m[c])],
                        d.get("error", ""), d.get("path", "")])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", required=True, help="table written by hand")
    parser.add_argument("--detected", default=DETECTED, help="CSV from collect_features.py")
    parser.add_argument("--review", default=REVIEW, help="folder of collect_features.py (cache + images)")
    parser.add_argument("--out", default=None, help="folder for the report / problems.csv (default: --review)")
    args = parser.parse_args()
    out = args.out or args.review
    os.makedirs(out, exist_ok=True)

    manual = load_manual(args.manual)
    detected = load_detected(args.detected)
    cache_path = os.path.join(args.review, "cache.json")
    cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}

    common = sorted(set(manual) & set(detected), key=sort_key)
    results = {k: check(manual[k], detected[k]) for k in common}

    report = os.path.join(out, "features_report.txt")
    lines = write_report(report, args, manual, detected, common, results)
    gallery = os.path.join(args.review, "problems.html")      # next to the images
    problems = write_gallery(gallery, common, manual, detected, cache, results, args.review)
    problems_csv = os.path.join(out, "problems.csv")
    write_problems_csv(problems_csv, problems, manual, detected, results)

    print("\n".join(lines[:5 + len(FEATURES) + 2]))
    print(f"\nSaved: {report}\nSaved: {gallery}\nSaved: {problems_csv}")


if __name__ == "__main__":
    main()
