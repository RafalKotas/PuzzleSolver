"""
Compares two versions of detected nonogram features against the manual table:
is the new version better?

For every feature (filename, difficulty, height, width) it shows on the puzzles
present in all three tables:
    errors before / errors after, fixed (wrong -> right), broken (right -> wrong)
and lists the broken puzzles (those need a look) and the fixed ones.

Usage (from the project root):
    python -m tools.nonogram.compare_feature_versions \
        --manual logs_and_notes/nonogram_manual_features.csv \
        --before logs_and_notes/baselines/v0_first200/nonogram_features_detected.csv \
        --after  logs_and_notes/baselines/v1_star_merge/nonogram_features_detected.csv \
        --out    logs_and_notes/baselines/v1_star_merge/compare_with_v0.txt
"""

import argparse
import os

from tools.nonogram.compare_features import key, norm_num, norm_text, read_table

FEATURES = ("filename", "difficulty", "height", "width")


def load(path, delimiter):
    return {key(r["source"], r["year"], r["month"], r["puzzle_no"]): r
            for r in read_table(path, delimiter) if r.get("source") and r["source"].strip()}


def value(row, feature):
    v = row.get(feature)
    return norm_text(v) if feature == "filename" else norm_num(v)


def label(k):
    source, year, month, no = k
    return f"{source} {year}/{int(month):02d}/{no}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", required=True)
    parser.add_argument("--before", required=True, help="detected CSV of the old version")
    parser.add_argument("--after", required=True, help="detected CSV of the new version")
    parser.add_argument("--out", help="also save the report to this file")
    args = parser.parse_args()

    manual, before, after = load(args.manual, ","), load(args.before, ","), load(args.after, ",")
    common = sorted(set(manual) & set(before) & set(after))
    n = len(common)
    pct = lambda x: f"{100 * x / n:5.1f}%" if n else "  -  "

    lines = [f"Manual : {args.manual}", f"Before : {args.before}", f"After  : {args.after}",
             f"Compared puzzles (in all three): {n}"]
    if len(before) != len(after):
        lines.append(f"NOTE: before has {len(before)} rows, after has {len(after)} – only the common ones are compared.")
    lines += ["", f"{'feature':<11}{'wrong before':>16}{'wrong after':>16}{'fixed':>8}{'broken':>8}   verdict",
              "-" * 72]

    details = []
    for feature in FEATURES:
        fixed, broken = [], []
        wrong_before = wrong_after = 0
        for k in common:
            truth = value(manual[k], feature)
            b, a = value(before[k], feature), value(after[k], feature)
            wb, wa = b != truth, a != truth
            wrong_before += wb
            wrong_after += wa
            if wb and not wa:
                fixed.append(f"  {label(k):26} manual {truth}  before {b}  after {a}")
            elif wa and not wb:
                broken.append(f"  {label(k):26} manual {truth}  before {b}  after {a}")
        verdict = "better" if wrong_after < wrong_before else ("WORSE" if wrong_after > wrong_before else "same")
        if broken and verdict == "better":
            verdict = "better, but check broken"
        lines.append(f"{feature:<11}{wrong_before:>7} ({pct(wrong_before)}){wrong_after:>7} ({pct(wrong_after)})"
                     f"{len(fixed):>8}{len(broken):>8}   {verdict}")
        details += ["", f"=== {feature.upper()}: BROKEN (right before, wrong now) – {len(broken)}"]
        details += broken or ["  (none)"]
        details += [f"=== {feature.upper()}: FIXED – {len(fixed)}"]
        details += fixed or ["  (none)"]

    report = "\n".join(lines + details) + "\n"
    print("\n".join(lines))
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\nFull report (with the lists): {args.out}")
    else:
        print("\n".join(details))


if __name__ == "__main__":
    main()
