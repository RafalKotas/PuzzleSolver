"""
Recognition accuracy of number crosswords (logiMix): detected values vs the manual table.

Checked features (detected == manual): difficulty, filename, cols, rows, white, clues
(white = number of white cells, clues = number of clue cells); also "sums" when the manual
table has that column (the clue numbers, "col,row:across/down" as in the detected CSV).
A pipeline error counts as wrong everywhere. Only puzzles present in both tables are
compared, so a manual table of 8 puzzles gives percentages over those 8.

Manual table: logs_and_notes/num_crossword_manual_features.csv
    source,year,month,puzzle_no,difficulty,filename,cols,rows,white,clues
    logiMix,2022,6,4,1,k03322,11,11,53,26
Detected values: review/num_crossword/num_crossword_features_detected.csv (collect_features.py).

Writes (by default into review/num_crossword/):
    features_report.txt   summary with percentages + wrong puzzles per feature
    problems.html         one card per puzzle with a wrong feature: ✓/✗ table, the board as
                          scanned next to the board drawn from the detected data, stars and
                          filename crops, consistency problems; filter buttons per feature
    problems.csv          the same as a table

Usage (from the project root):
    python -m tools.num_crossword.compare_features --manual logs_and_notes/num_crossword_manual_features.csv
"""

import argparse
import csv
import html
import json
import os
from collections import Counter

from tools.architect.compare_features import (CSS, JS, diff_positions, key, label, load_detected, norm_num,
                                              norm_text, read_rows, sort_key)

REVIEW = os.path.join("review", "num_crossword")
DETECTED = os.path.join(REVIEW, "num_crossword_features_detected.csv")
BASE_FEATURES = ("difficulty", "filename", "cols", "rows", "white", "clues")
NUMBER_FEATURES = ("difficulty", "cols", "rows", "white", "clues")


def load_manual(path):
    """Manual table -> {key: row}; needs year, month, puzzle_no and the base features."""
    rows, header = read_rows(path)
    if not rows:
        raise SystemExit(f"{path}: no rows")
    missing = [c for c in ("year", "month", "puzzle_no") + BASE_FEATURES if c not in rows[0]]
    if missing:
        raise SystemExit(f"{path}: missing columns {missing}; header is: {header[:150]!r}")
    return {key(r.get("source"), r["year"], r["month"], r["puzzle_no"]): r
            for r in rows if r.get("year") and r.get("puzzle_no")}


def paths_from_cache(cache):
    """{key: scan path} from the cache of collect_features (paths .../<source>/<year>/<month>/<no>.png)."""
    out = {}
    for path in cache:
        parts = path.replace("\\", "/").split("/")
        if len(parts) >= 4:
            out[key(parts[-4], parts[-3], parts[-2], parts[-1].rsplit(".", 1)[0])] = path
    return out


def add_paths(detected, cache):
    """
    Fills a missing "path" (a CSV written with collect_features --short has no path column)
    from the cache, so the cards can show the images and link the scan.
    """
    paths = paths_from_cache(cache)
    for k, d in detected.items():
        if not d.get("path") and k in paths:
            d["path"] = paths[k]


def features_of(manual):
    """The base features, plus "sums" when the manual table has that column."""
    has_sums = any("sums" in r for r in manual.values())
    return BASE_FEATURES + (("sums",) if has_sums else ())


def norm_sums(v):
    """'1,1:12/9  4,1:5/.' -> sorted set of items, so order and spacing do not matter."""
    return tuple(sorted(norm_text(v).split()))


def check(m, d, features):
    if norm_text(d.get("error")):
        return {f: False for f in features}
    ok = {"filename": norm_text(d.get("filename")) == norm_text(m["filename"])}
    for f in NUMBER_FEATURES:
        ok[f] = norm_num(d.get(f)) == norm_num(m[f])
    if "sums" in features:
        ok["sums"] = norm_sums(d.get("sums")) == norm_sums(m.get("sums"))
    return ok


def sums_diff(m, d):
    """Clue cells whose numbers differ: 'col,row: manual a/d -> detected a/d'."""
    split = lambda v: dict(item.split(":", 1) for item in norm_sums(v) if ":" in item)
    ms, ds = split(m), split(d)
    return [f"{c}: {ms.get(c, '-')} -> {ds.get(c, '-')}" for c in sorted(set(ms) | set(ds), key=cell_key)
            if ms.get(c) != ds.get(c)]


def cell_key(c):
    col, row = (int(v) for v in c.split(","))
    return row, col


def write_report(path, args, manual, detected, common, results, features):
    total = len(common)
    pct = lambda n: f"{100 * n / total:5.1f}%" if total else "   -"
    wrong = {f: [k for k in common if not results[k][f]] for f in features}
    errors = [k for k in common if norm_text(detected[k].get("error"))]
    any_wrong = [k for k in common if not all(results[k].values())]

    lines = [f"Manual table : {args.manual} ({len(manual)} rows)",
             f"Detected     : {args.detected} ({len(detected)} rows)",
             f"Compared     : {total} puzzles (in both tables)", "",
             "SUMMARY (wrong / compared)"]
    for f in features:
        lines.append(f"  {f:34}: {len(wrong[f]):4}  ({pct(len(wrong[f]))})")
    lines.append(f"  {'pipeline errors':34}: {len(errors):4}  ({pct(len(errors))})  - counted as wrong everywhere")
    lines.append(f"  {'puzzles with any feature wrong':34}: {len(any_wrong):4}  ({pct(len(any_wrong))})")

    confusions = Counter()
    for i, f in enumerate(features, start=1):
        lines += ["", "=" * 78, f"{i}. {f.upper()} WRONG - {len(wrong[f])} ({pct(len(wrong[f])).strip()})", "=" * 78]
        for k in wrong[f]:
            if f == "sums":
                lines.append(f"{label(k):30} " + "; ".join(sums_diff(manual[k].get("sums"), detected[k].get("sums"))))
                continue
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
    lines += ["", f"Manual rows without a detected scan (not processed / no scan): {len(set(manual) - set(detected))}"]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return lines


def card(k, m, d, entry, ok, failed, features, review_dir):
    e = html.escape
    mark = lambda f: "<span class='ok'>✓</span>" if ok[f] else "<span class='no'>✗</span>"
    rows = "".join(f"<tr><td>{mark(f)}</td><td>{f}</td><td class='v'>detected <b>{e(d.get(f) or '–')}</b>"
                   + ("" if ok[f] else f" · manual {e(m.get(f) or '–')}") + "</td></tr>"
                   for f in features if f != "sums")
    if "sums" in features:
        diff = "" if ok["sums"] else "<pre>" + e("\n".join(sums_diff(m.get("sums"), d.get("sums")))) + "</pre>"
        rows += f"<tr><td>{mark('sums')}</td><td>sums</td><td class='v'>{diff}</td></tr>"
    images = entry.get("images") or {}

    def img(name, cls):
        rel = images.get(name)
        return f"<div class='img {cls}'><img loading='lazy' src='{e(rel)}'></div>" if rel else \
               "<div class='err'>(no image)</div>"

    problems = entry.get("problems") or []
    original = os.path.relpath(d["path"], review_dir).replace("\\", "/") if d.get("path") else ""
    error = norm_text(d.get("error"))
    return (f"<div class='card' data-fails='{'|'.join(failed)}{'|2+' if len(failed) >= 2 else ''}"
            f"{'|error' if error else ''}'>"
            f"<div><h3>{e(label(k))}</h3>"
            f"<div class='path'><a href='{e(original)}' target='_blank' style='color:#9ab'>{e(d.get('path', ''))}</a></div>"
            f"<table class='t'>{rows}</table>"
            + (f"<div class='err'>{e(error)}</div>" if error else "")
            + (f"<div class='lbl'>consistency problems</div><pre>{e(chr(10).join(problems))}</pre>" if problems else "")
            + f"<div class='lbl'>stars → difficulty</div>{img('stars', 'small')}"
            f"<div class='lbl'>ID → filename</div>{img('id', 'small')}</div>"
            f"<div><div class='lbl'>board: left as scanned, right drawn from the detected data "
            f"(across yellow, down blue, problems red)</div>{img('board', 'board')}</div></div>")


def write_gallery(path, common, manual, detected, cache, results, features, review_dir):
    problems = [k for k in common if not all(results[k].values())]
    counts = Counter(f for k in problems for f in features if not results[k][f])
    cards = [card(k, manual[k], detected[k], cache.get(detected[k].get("path", ""), {}), results[k],
                  [f for f in features if not results[k][f]], features, review_dir) for k in problems]
    two_plus = sum(1 for k in problems if sum(not v for v in results[k].values()) >= 2)
    buttons = [f"<button data-f='ALL' class='on' onclick=\"pick('ALL')\">all ({len(problems)})</button>"]
    buttons += [f"<button data-f='{f}' onclick=\"pick('{f}')\">{f} ({counts[f]})</button>" for f in features]
    buttons.append(f"<button data-f='2+' onclick=\"pick('2+')\">2+ wrong ({two_plus})</button>")
    total = len(common)
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>num_crossword problems</title>"
            f"<style>{CSS}</style><script>{JS}</script></head><body><header>"
            f"<h1>Number crosswords with a wrong feature – {len(problems)} of {total} "
            f"({100 * len(problems) / max(1, total):.1f}%)</h1>"
            f"<div class='f'>{''.join(buttons)}</div>"
            f"<div class='info'>{' / '.join(features)}: detected vs the manual table. "
            f"Click the path to open the original scan.</div></header>"
            f"<main>{''.join(cards) or '<p>No problems.</p>'}</main></body></html>")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    return problems


def write_problems_csv(path, problems, manual, detected, results, features):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "year", "month", "puzzle_no", "failed", "n_failed",
                    *[f"{c}_{s}" for c in features for s in ("detected", "manual")], "error", "path"])
        for k in problems:
            m, d = manual[k], detected[k]
            failed = [f for f in features if not results[k][f]]
            w.writerow([*k, ";".join(failed), len(failed),
                        *[v for c in features for v in (d.get(c, ""), m.get(c, ""))],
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
    features = features_of(manual)
    cache_path = os.path.join(args.review, "cache.json")
    cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}

    add_paths(detected, cache)

    common = sorted(set(manual) & set(detected), key=sort_key)
    results = {k: check(manual[k], detected[k], features) for k in common}

    report = os.path.join(out, "features_report.txt")
    lines = write_report(report, args, manual, detected, common, results, features)
    gallery = os.path.join(args.review, "problems.html")      # next to the images
    problems = write_gallery(gallery, common, manual, detected, cache, results, features, args.review)
    problems_csv = os.path.join(out, "problems.csv")
    write_problems_csv(problems_csv, problems, manual, detected, results, features)

    print("\n".join(lines[:5 + len(features) + 2]))
    print(f"\nSaved: {report}\nSaved: {gallery}\nSaved: {problems_csv}")


if __name__ == "__main__":
    main()