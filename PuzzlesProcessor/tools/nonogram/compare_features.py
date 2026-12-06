"""
Compares detected nonogram features with the manually written table.

Manual table (tab separated, first line = header):
    source  year  month  puzzle_no  difficulty  filename  height  width  unique
Detected values: the CSV written by review_gallery.py
    (review/nonogram_manual_features.csv, or a CSV exported from the review page).

Report sections:
  1. filename - wrong length      (the worst case: a wrong piece of the image was read)
  2. filename - wrong characters  (same length, some characters differ)
  3. difficulty wrong
  4. height wrong
  5. width wrong
Each with the number of puzzles and the percentage of all compared puzzles.
A missing detected value (detection error) counts as wrong.
At the end: which characters are confused in filenames, and rows present only
in one of the two tables.

Usage (from the PuzzlesProcessor folder):
    python compare_features.py --manual logs_and_notes/nonogram_manual_features_table.txt
    python compare_features.py --manual ... --detected review/nonogram_manual_features.csv
                               --out logs_and_notes/features_report.txt
"""

import argparse
import csv
import io
import os
import re
from collections import Counter

DETECTED = os.path.join("../../review", "nonogram_features_detected.csv")
OUT = os.path.join("../../logs_and_notes", "features_report.txt")


def norm_num(v):
    """'07' -> '7', '4.0' -> '4', '' / None -> None; other text stays as it is."""
    if v is None:
        return None
    v = str(v).strip()
    if v == "" or v.lower() in ("none", "null", "nan"):
        return None
    try:
        f = float(v)
        return str(int(f)) if f.is_integer() else v
    except ValueError:
        return v


def norm_text(v):
    if v is None:
        return None
    v = str(v).strip()
    return None if v == "" or v.lower() in ("none", "null") else v


def key(source, year, month, puzzle_no):
    return (source.strip(), norm_num(year), norm_num(month), puzzle_no.strip())


def sort_key(k):
    source, year, month, no = k
    nums = tuple(int(n) for n in re.findall(r"\d+", no)) or (10 ** 9,)
    return (source, int(year or 0), int(month or 0), nums, no)


def read_table(path, default_delimiter):
    """
        Reads a CSV / TSV file written by a script or saved from Excel.
        Handles UTF-8 (with or without BOM), UTF-16 and Windows-1250 and finds the
        delimiter (comma, semicolon or tab) from the header line.
    """
    with open(path, "rb") as f:
        raw = f.read()

    signatures = {b"\x89PNG": "a PNG image", b"PK\x03\x04": "an .xlsx / zip file",
                  b"\xd0\xcf\x11\xe0": "an old Excel .xls file"}
    for sig, what in signatures.items():
        if raw.startswith(sig):
            raise SystemExit(f"{path} is not a text table, it is {what}. "
                             f"Save it as CSV (or regenerate it with review_gallery.py).")

    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        for enc in ("utf-8-sig", "cp1250"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue

    header = text.splitlines()[0] if text else ""
    delimiter = max((",", ";", "\t"), key=header.count) if header else default_delimiter
    rows = list(csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter))
    needed = {"source", "year", "month", "puzzle_no", "difficulty", "filename", "height", "width"}
    missing = needed - set(rows[0].keys() if rows else [])
    if missing:
        raise SystemExit(f"{path}: missing columns {sorted(missing)}; header is: {header[:120]!r}")
    return rows


def load_manual(path):
    rows = {}
    for r in read_table(path, "\t"):
        if not r.get("source") or not r["source"].strip():
            continue
        rows[key(r["source"], r["year"], r["month"], r["puzzle_no"])] = r
    return rows


def load_detected(path):
    rows = {}
    for r in read_table(path, ","):
        if not r.get("source") or not r["source"].strip():
            continue
        rows[key(r["source"], r["year"], r["month"], r["puzzle_no"])] = r
    return rows


def label(k):
    source, year, month, no = k
    return f"{source} {year}/{int(month):02d}/{no}"


def diff_positions(a, b):
    """Positions (1-based) where two strings of equal length differ, e.g. '3:4->9'."""
    return [f"{i + 1}:{x}->{y}" for i, (x, y) in enumerate(zip(a, b)) if x != y]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", required=True, help="tab separated table written by hand")
    parser.add_argument("--detected", default=DETECTED)
    parser.add_argument("--out", default=OUT)
    args = parser.parse_args()

    manual = load_manual(args.manual)
    detected = load_detected(args.detected)
    common = sorted(set(manual) & set(detected), key=sort_key)
    only_manual = sorted(set(manual) - set(detected), key=sort_key)
    only_detected = sorted(set(detected) - set(manual), key=sort_key)
    total = len(common)

    wrong_len, wrong_chars = [], []
    wrong = {"difficulty": [], "height": [], "width": []}
    confusions = Counter()
    errors = []

    for k in common:
        m, d = manual[k], detected[k]
        if norm_text(d.get("error")):
            errors.append(f"{label(k)}  {d['error']}")

        mf, df = norm_text(m["filename"]), norm_text(d.get("filename"))
        if mf != df:
            if df is None or len(df) != len(mf):
                wrong_len.append(f"{label(k):28} manual {mf:8}  detected {df or '(none)':10} "
                                 f"length {len(df) if df else 0} instead of {len(mf)}")
            else:
                pos = diff_positions(mf, df)
                confusions.update(p.split(":", 1)[1] for p in pos)
                wrong_chars.append(f"{label(k):28} manual {mf:8}  detected {df:8}  {', '.join(pos)}")

        for field in wrong:
            mv, dv = norm_num(m[field]), norm_num(d.get(field))
            if mv != dv:
                wrong[field].append(f"{label(k):28} manual {mv:>4}  detected {dv or '(none)':>6}")

    def pct(n):
        return f"{100 * n / total:.2f}%" if total else "-"

    lines = [
        f"Manual table : {args.manual} ({len(manual)} rows)",
        f"Detected     : {args.detected} ({len(detected)} rows)",
        f"Compared     : {total} nonograms (present in both)",
        "",
        "SUMMARY",
        f"  filename wrong length     : {len(wrong_len):4}  ({pct(len(wrong_len))})",
        f"  filename wrong characters : {len(wrong_chars):4}  ({pct(len(wrong_chars))})",
        f"  filename wrong (together) : {len(wrong_len) + len(wrong_chars):4}  "
        f"({pct(len(wrong_len) + len(wrong_chars))})",
    ]
    for field, items in wrong.items():
        lines.append(f"  {field + ' wrong':26}: {len(items):4}  ({pct(len(items))})")
    lines.append(f"  detection errors          : {len(errors):4}  ({pct(len(errors))})  "
                 f"- their missing values are counted as wrong above")

    def section(title, items):
        lines.extend(["", "=" * 78, f"{title} - {len(items)} ({pct(len(items))})", "=" * 78])
        lines.extend(items or ["(none)"])

    section("1. FILENAME - WRONG LENGTH", wrong_len)
    section("2. FILENAME - WRONG CHARACTERS", wrong_chars)
    section("3. DIFFICULTY WRONG", wrong["difficulty"])
    section("4. HEIGHT WRONG", wrong["height"])
    section("5. WIDTH WRONG", wrong["width"])

    lines.extend(["", "=" * 78, "FILENAME CHARACTER CONFUSIONS (manual -> detected, only same-length cases)",
                  "=" * 78])
    lines.extend([f"  {c}: {n}" for c, n in confusions.most_common()] or ["(none)"])

    section("DETECTION ERRORS", errors)
    lines.extend(["", f"ONLY IN THE MANUAL TABLE (no scan / not processed): {len(only_manual)}"])
    lines.extend(f"  {label(k)}" for k in only_manual)
    lines.extend(["", f"ONLY IN THE DETECTED TABLE (missing in the manual table): {len(only_detected)}"])
    lines.extend(f"  {label(k)}" for k in only_detected)

    report = "\n".join(lines) + "\n"
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report)
    print("\n".join(lines[:15]))
    print(f"\nFull report: {args.out}")


if __name__ == "__main__":
    main()
