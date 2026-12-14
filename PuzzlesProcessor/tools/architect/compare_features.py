"""
Recognition accuracy of Architect (logiMix) puzzles: detected values vs the manual table.

Checked features:
    difficulty                         detected == manual
    filename                           detected == manual (e.g. a01234)
    height                             detected == manual (number of grid rows)
    width                              detected == manual (number of grid columns)
    rows_columns_sums_consistency      sum of row clues == sum of column clues
    rows_sums_houses_consistency       sum of row clues == number of houses on the board
    columns_sums_houses_consistency    sum of column clues == number of houses on the board
The last three need no manual values (every house has exactly one tank). A puzzle with
no clues read at all counts as wrong there. A pipeline error counts as wrong everywhere.

Manual table: logs_and_notes/architect_manual_features.csv, written by hand, the same layout
as the nonogram table (UTF-8, UTF-16 or Windows-1250; comma, semicolon or tab):
    source,year,month,puzzle_no,difficulty,filename,height,width,unique
    logiMix,2022,06,13_1_edited,1,a06319,15,11,Y
puzzle_no = scan file name without .png; other columns (e.g. unique) are ignored.
Header names are not case sensitive; "puzzle_no" may also be called puzzle / puzzle_number /
no / nr, and without a "source" column every row is taken as logiMix.

Detected values: review/architect/architect_features_detected.csv from collect_features.py.

Writes (by default into review/architect/):
    features_report.txt             summary with percentages + list of wrong puzzles per feature
                                    + diagnostics (clue counts vs grid size, uneven grid rows)
    problems.html                   one card per puzzle with a wrong feature: ✓/✗ table, the
                                    board with everything that was read drawn on it, stars and
                                    filename crops, clues, sums, houses; filter buttons per feature
    problems.csv                    the same as a table

Usage (from the project root):
    python -m tools.architect.compare_features --manual logs_and_notes/architect_manual_features.csv
    python -m tools.architect.compare_features --manual ... --detected logs_and_notes/baselines/<name>/architect_features_detected.csv
"""

import argparse
import csv
import html
import io
import json
import os
import re
from collections import Counter

REVIEW = os.path.join("review", "architect")
DETECTED = os.path.join(REVIEW, "architect_features_detected.csv")

COMPARED = ("difficulty", "filename", "height", "width")
CONSISTENCY = ("rows_columns_sums_consistency", "rows_sums_houses_consistency", "columns_sums_houses_consistency")
FEATURES = COMPARED + CONSISTENCY

PUZZLE_NO_NAMES = ("puzzle_no", "puzzle", "puzzle_number", "puzzle_id", "no", "nr", "number")


# ---------------------------------------------------------------------------
# Reading tables
# ---------------------------------------------------------------------------

def read_rows(path):
    """CSV / TSV -> list of dicts with lower-case keys (spaces -> _). Finds encoding and delimiter."""
    with open(path, "rb") as f:
        raw = f.read()
    for sig, what in ((b"\x89PNG", "a PNG image"), (b"PK\x03\x04", "an .xlsx / zip file"),
                      (b"\xd0\xcf\x11\xe0", "an old Excel .xls file")):
        if raw.startswith(sig):
            raise SystemExit(f"{path} is not a text table, it is {what}. Save it as CSV.")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1250")
    header = text.splitlines()[0] if text else ""
    delimiter = max((",", ";", "\t"), key=header.count)
    rows = []
    for r in csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter):
        rows.append({(k or "").strip().lower().replace(" ", "_"): (v or "").strip() for k, v in r.items()})
    return rows, header


def norm_num(v):
    """'07' -> '7', '4.0' -> '4', '' / None -> None; other text stays as it is."""
    if v is None:
        return None
    v = str(v).strip()
    if v == "" or v.lower() in ("none", "null", "nan"):
        return None
    if not re.fullmatch(r"-?\d+(\.\d+)?", v):          # e.g. "13_1": text (float() would read it as 131)
        return v
    f = float(v)
    return str(int(f)) if f.is_integer() else v


def norm_text(v):
    v = None if v is None else str(v).strip()
    return None if not v or v.lower() in ("none", "null") else v


def key(source, year, month, puzzle_no):
    return (source or "logiMix", norm_num(year), norm_num(month), norm_num(puzzle_no))


def sort_key(k):
    source, year, month, no = k
    nums = tuple(int(n) for n in re.findall(r"\d+", no or "")) or (10 ** 9,)
    return source, int(year or 0), int(month or 0), nums, no or ""


def load_manual(path):
    rows, header = read_rows(path)
    if not rows:
        raise SystemExit(f"{path}: no rows")
    no_col = next((n for n in PUZZLE_NO_NAMES if n in rows[0]), None)
    missing = [c for c in ("year", "month") + COMPARED if c not in rows[0]] + ([] if no_col else ["puzzle_no"])
    if missing:
        raise SystemExit(f"{path}: missing columns {missing}; header is: {header[:150]!r}")
    out = {}
    for r in rows:
        if not r.get("year") or not r.get(no_col):
            continue                                        # empty / unfinished line
        out[key(r.get("source"), r["year"], r["month"], r[no_col])] = r
    return out


def load_detected(path):
    rows, _ = read_rows(path)
    return {key(r["source"], r["year"], r["month"], r["puzzle_no"]): r for r in rows if r.get("source")}


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def to_int(v):
    v = norm_num(v)
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def clue_list(v):
    return [int(x) for x in (v or "").split()]


def consistency(d):
    """{feature: True / False} for the three consistency checks of one detected row."""
    rows, cols = clue_list(d.get("row_clues")), clue_list(d.get("column_clues"))
    rs, cs, houses = to_int(d.get("row_sum")), to_int(d.get("column_sum")), to_int(d.get("houses"))
    error = norm_text(d.get("error"))
    have = not error and rows and cols and houses is not None
    return {
        "rows_columns_sums_consistency": bool(have and rs == cs),
        "rows_sums_houses_consistency": bool(have and rs == houses),
        "columns_sums_houses_consistency": bool(have and cs == houses),
    }


def check(m, d):
    error = norm_text(d.get("error"))
    ok = {f: False for f in FEATURES}
    if error:
        return ok
    ok["filename"] = norm_text(d.get("filename")) == norm_text(m["filename"])
    for f in ("difficulty", "height", "width"):
        ok[f] = norm_num(d.get(f)) == norm_num(m[f])
    ok.update(consistency(d))
    return ok


def diagnostics(d):
    """Likely causes, independent of the manual table."""
    notes = []
    if norm_text(d.get("error")):
        return notes
    h, w = to_int(d.get("height")), to_int(d.get("width"))
    nr, nc = len(clue_list(d.get("row_clues"))), len(clue_list(d.get("column_clues")))
    if h is not None and nr != h:
        notes.append(f"row clues {nr} ≠ height {h}")
    if w is not None and nc != w:
        notes.append(f"column clues {nc} ≠ width {w}")
    synthetic = to_int(d.get("synthetic_cells"))
    if synthetic:
        notes.append(f"{synthetic} reconstructed cells (broken grid lines)")
    lengths = set(clue_list(d.get("grid_row_lengths")))
    if len(lengths) > 1:
        notes.append(f"grid rows of different length {sorted(lengths)}")
    return notes


def label(k):
    source, year, month, no = k
    return f"{source} {year}/{int(month):02d}/{no}"


def diff_positions(a, b):
    return [f"{i + 1}:{x}->{y}" for i, (x, y) in enumerate(zip(a, b)) if x != y]


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def value_line(k, m, d, f):
    if f in COMPARED:
        return f"{label(k):24} manual {m[f] or '–':>7}   detected {d.get(f) or '(none)':>7}"
    rs, cs, houses = d.get("row_sum") or "–", d.get("column_sum") or "–", d.get("houses") or "–"
    return f"{label(k):24} rows sum {rs:>3}   columns sum {cs:>3}   houses {houses:>3}"


def write_report(path, args, manual, detected, common, results, all_consistency, diag):
    total = len(common)

    def pct(n, of=None):
        of = total if of is None else of
        return f"{100 * n / of:5.1f}%" if of else "   -"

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

    n_all = len(all_consistency)
    lines += ["", f"CONSISTENCY ON ALL DETECTED SCANS (no manual values needed): {n_all} scans"]
    for f in CONSISTENCY:
        n = sum(1 for ok in all_consistency.values() if not ok[f])
        lines.append(f"  {f:34}: {n:4}  ({pct(n, n_all)})")

    confusions = Counter()
    for i, f in enumerate(FEATURES, start=1):
        lines += ["", "=" * 78, f"{i}. {f.upper()} WRONG - {len(wrong[f])} ({pct(len(wrong[f])).strip()})", "=" * 78]
        for k in wrong[f]:
            line = value_line(k, manual[k], detected[k], f)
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

    lines += ["", "=" * 78, f"DIAGNOSTICS - likely causes ({len(diag)} compared puzzles)", "=" * 78]
    lines += [f"{label(k):24} {'; '.join(diag[k])}" for k in common if k in diag] or ["(none)"]

    lines += ["", "=" * 78, f"PIPELINE ERRORS - {len(errors)}", "=" * 78]
    lines += [f"{label(k):24} {detected[k]['error']}" for k in errors] or ["(none)"]

    only_m = sorted(set(manual) - set(detected), key=sort_key)
    only_d = sorted(set(detected) - set(manual), key=sort_key)
    lines += ["", f"ONLY IN THE MANUAL TABLE (no scan / not processed): {len(only_m)}"]
    lines += [f"  {label(k)}" for k in only_m]
    lines += ["", f"ONLY IN THE DETECTED TABLE (not written by hand yet): {len(only_d)}"]
    lines += [f"  {label(k)}" for k in only_d]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return lines


# ---------------------------------------------------------------------------
# Problems gallery
# ---------------------------------------------------------------------------

CSS = """
body{font-family:system-ui,sans-serif;margin:0;background:#1d1f22;color:#ddd}
header{position:sticky;top:0;z-index:5;background:#2a2d31;padding:10px 18px;border-bottom:1px solid #444}
header h1{font-size:17px;margin:0 0 6px}
.f button{background:#3a3e44;color:#ddd;border:1px solid #555;border-radius:4px;padding:3px 9px;margin:2px;cursor:pointer;font-size:13px}
.f button.on{background:#5b7cfa;border-color:#5b7cfa;color:#fff}
.info{font-size:13px;color:#aaa;margin-top:4px;line-height:1.5}
main{padding:12px 18px 40px}
.card{background:#2a2d31;border:1px solid #3c4046;border-radius:6px;padding:12px;margin-bottom:16px;
      display:grid;grid-template-columns:470px 1fr;gap:16px}
.card h3{margin:0 0 4px;font-size:16px;color:#fff}
.path{font-size:12px;color:#999;margin-bottom:8px;word-break:break-all}
table.t{border-collapse:collapse;margin:6px 0 10px}
table.t td{padding:3px 10px 3px 0;font-size:14px;vertical-align:top}
table.t td.v{font-family:ui-monospace,monospace;font-size:13px;color:#bbb}
.ok{color:#5fd07a;font-weight:700}.no{color:#ff6b6b;font-weight:700}
.lbl{font-size:12px;color:#aaa;text-transform:uppercase;letter-spacing:.04em;margin:8px 0 3px}
.img{background:#fff;border-radius:4px;padding:4px;display:inline-block;max-width:100%}
.img img{max-width:100%;display:block}
.small img{max-height:150px}
.board img{max-height:900px}
pre{font-size:13px;background:#1d1f22;padding:6px 8px;border-radius:4px;margin:4px 0;line-height:1.25}
.diag{color:#ffd38a;font-size:13px;margin:4px 0}
.err{color:#f6b3b3;font-size:13px}
.hidden{display:none}
"""

JS = """
function pick(f){document.querySelectorAll('.card').forEach(c=>c.classList.toggle('hidden',
  f!=='ALL'&&!c.dataset.fails.split('|').includes(f)));
 document.querySelectorAll('.f button').forEach(b=>b.classList.toggle('on',b.dataset.f===f));}
"""


def card(k, m, d, entry, ok, failed, review_dir, notes):
    e = html.escape
    mark = lambda f: "<span class='ok'>✓</span>" if ok[f] else "<span class='no'>✗</span>"
    rs, cs, houses = d.get("row_sum") or "–", d.get("column_sum") or "–", d.get("houses") or "–"
    values = {
        "rows_columns_sums_consistency": f"rows {rs} · columns {cs}",
        "rows_sums_houses_consistency": f"rows {rs} · houses {houses}",
        "columns_sums_houses_consistency": f"columns {cs} · houses {houses}",
    }
    rows = ""
    for f in FEATURES:
        if f in COMPARED:
            v = f"detected <b>{e(d.get(f) or '–')}</b>" + ("" if ok[f] else f" · manual {e(m[f] or '–')}")
        else:
            v = values[f]
        rows += f"<tr><td>{mark(f)}</td><td>{f}</td><td class='v'>{v}</td></tr>"

    images = entry.get("images") or {}

    def img(name, cls):
        rel = images.get(name)
        return f"<div class='img {cls}'><img loading='lazy' src='{e(rel)}'></div>" if rel else \
               "<div class='err'>(no image)</div>"

    board_txt = "\n".join(entry.get("board") or []) or "(no board)"
    original = os.path.relpath(d.get("path", ""), review_dir).replace("\\", "/")
    error = norm_text(d.get("error"))
    return (
        f"<div class='card' data-fails='{'|'.join(failed)}{'|2+' if len(failed) >= 2 else ''}"
        f"{'|error' if error else ''}'>"
        f"<div><h3>{e(label(k))}</h3>"
        f"<div class='path'><a href='{e(original)}' target='_blank' style='color:#9ab'>{e(d.get('path', ''))}</a></div>"
        f"<table class='t'>{rows}</table>"
        + (f"<div class='err'>{e(error)}</div>" if error else "")
        + "".join(f"<div class='diag'>⚠ {e(n)}</div>" for n in notes)
        + f"<div class='lbl'>row clues</div><pre>{e(d.get('row_clues') or '–')}</pre>"
        f"<div class='lbl'>column clues</div><pre>{e(d.get('column_clues') or '–')}</pre>"
        f"<div class='lbl'>board (H = house)</div><pre>{e(board_txt)}</pre>"
        f"<div class='lbl'>stars → difficulty</div>{img('stars', 'small')}"
        f"<div class='lbl'>ID → filename</div>{img('id', 'small')}</div>"
        f"<div><div class='lbl'>board: cells blue (reconstructed purple), houses green, row clues red, column clues orange, "
        f"stars yellow, filename magenta</div>{img('board', 'board')}</div></div>")


def write_gallery(path, common, manual, detected, cache, results, diag, review_dir):
    problems = [k for k in common if not all(results[k].values())]
    counts = Counter(f for k in problems for f in FEATURES if not results[k][f])
    cards = []
    for k in problems:
        d = detected[k]
        failed = [f for f in FEATURES if not results[k][f]]
        cards.append(card(k, manual[k], d, cache.get(d.get("path", ""), {}), results[k], failed,
                          review_dir, diag.get(k, [])))
    two_plus = sum(1 for k in problems if sum(not v for v in results[k].values()) >= 2)
    errors = sum(1 for k in problems if norm_text(detected[k].get("error")))
    buttons = [f"<button data-f='ALL' class='on' onclick=\"pick('ALL')\">all ({len(problems)})</button>"]
    buttons += [f"<button data-f='{f}' onclick=\"pick('{f}')\">{f} ({counts[f]})</button>" for f in FEATURES]
    buttons.append(f"<button data-f='2+' onclick=\"pick('2+')\">2+ wrong ({two_plus})</button>")
    if errors:
        buttons.append(f"<button data-f='error' onclick=\"pick('error')\">pipeline error ({errors})</button>")
    total = len(common)
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Architect problems</title>"
            f"<style>{CSS}</style><script>{JS}</script></head><body><header>"
            f"<h1>Architect puzzles with a wrong feature – {len(problems)} of {total} "
            f"({100 * len(problems) / max(1, total):.1f}%)</h1>"
            f"<div class='f'>{''.join(buttons)}</div>"
            f"<div class='info'>difficulty / filename / height / width: detected vs the manual table. "
            f"Consistency: sum of row clues = sum of column clues = number of houses. "
            f"⚠ = likely cause. Click the path to open the original scan.</div></header>"
            f"<main>{''.join(cards) or '<p>No problems.</p>'}</main></body></html>")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    return problems


def write_problems_csv(path, problems, manual, detected, results, diag):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "year", "month", "puzzle_no", "failed", "n_failed",
                    *[f"{c}_{s}" for c in COMPARED for s in ("detected", "manual")],
                    "row_sum", "column_sum", "houses", "diagnostics", "error", "path"])
        for k in problems:
            m, d = manual[k], detected[k]
            failed = [f for f in FEATURES if not results[k][f]]
            w.writerow([*k, ";".join(failed), len(failed),
                        *[v for c in COMPARED for v in (d.get(c, ""), m[c])],
                        d.get("row_sum", ""), d.get("column_sum", ""), d.get("houses", ""),
                        "; ".join(diag.get(k, [])), d.get("error", ""), d.get("path", "")])


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", required=True, help="table written by hand")
    parser.add_argument("--detected", default=DETECTED, help="CSV from collect_features.py")
    parser.add_argument("--review", default=REVIEW, help="folder of collect_features.py (cache + images)")
    parser.add_argument("--out", default=None, help="folder for the report / gallery (default: --review)")
    args = parser.parse_args()
    out = args.out or args.review
    os.makedirs(out, exist_ok=True)

    manual = load_manual(args.manual)
    detected = load_detected(args.detected)
    cache_path = os.path.join(args.review, "cache.json")
    cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}

    common = sorted(set(manual) & set(detected), key=sort_key)
    results = {k: check(manual[k], detected[k]) for k in common}
    all_consistency = {k: consistency(d) for k, d in detected.items()}
    diag = {k: n for k in common if (n := diagnostics(detected[k]))}

    report = os.path.join(out, "features_report.txt")
    lines = write_report(report, args, manual, detected, common, results, all_consistency, diag)

    gallery = os.path.join(out, "problems.html")
    # image paths in the cache are relative to --review; the page must sit there to show them
    if os.path.abspath(out) != os.path.abspath(args.review):
        gallery = os.path.join(args.review, "problems.html")
    problems = write_gallery(gallery, common, manual, detected, cache, results, diag, args.review)
    problems_csv = os.path.join(out, "problems.csv")
    write_problems_csv(problems_csv, problems, manual, detected, results, diag)

    print("\n".join(lines[:5 + len(FEATURES) + 3 + 2 + len(CONSISTENCY)]))
    print(f"\nSaved: {report}\nSaved: {gallery}\nSaved: {problems_csv}")


if __name__ == "__main__":
    main()
