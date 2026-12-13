"""
Compares two versions of detected Architect features: is the new version better?

For every feature it shows, on the puzzles present in all three tables
(manual, before, after):
    errors before / errors after, fixed (wrong -> right), broken (right -> wrong)
and lists the broken puzzles (those need a look) and the fixed ones.

Features are the same as in compare_features.py: difficulty, filename, height, width
(against the manual table) and the three consistency checks (sums of the clues and
the number of houses).

Usage (from the project root):
    python -m tools.architect.compare_feature_versions \
        --manual logs_and_notes/architect_manual_features.csv \
        --before logs_and_notes/baselines/architect/v0_start/architect_features_detected.csv \
        --after  logs_and_notes/baselines/architect/v1_merge_digits70/architect_features_detected.csv \
        --out    logs_and_notes/baselines/architect/v1_merge_digits70/compare_with_v0_start.txt
"""

import argparse
import os

from tools.architect.compare_features import FEATURES, check, label, load_detected, load_manual, sort_key


def shown(row, manual_row, feature):
    """Short text of the value behind a feature, for the fixed / broken lists."""
    if feature in ("difficulty", "filename", "height", "width"):
        return row.get(feature) or "(none)"
    return f"rows {row.get('row_sum') or '-'} columns {row.get('column_sum') or '-'} houses {row.get('houses') or '-'}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manual", required=True)
    parser.add_argument("--before", required=True, help="detected CSV of the old version")
    parser.add_argument("--after", required=True, help="detected CSV of the new version")
    parser.add_argument("--out", help="also save the report to this file")
    args = parser.parse_args()

    manual, before, after = load_manual(args.manual), load_detected(args.before), load_detected(args.after)
    common = sorted(set(manual) & set(before) & set(after), key=sort_key)
    n = len(common)
    pct = lambda x: f"{100 * x / n:5.1f}%" if n else "  -  "
    ok_before = {k: check(manual[k], before[k]) for k in common}
    ok_after = {k: check(manual[k], after[k]) for k in common}

    lines = [f"Manual : {args.manual}", f"Before : {args.before}", f"After  : {args.after}",
             f"Compared puzzles (in all three): {n}"]
    if len(before) != len(after):
        lines.append(f"NOTE: before has {len(before)} rows, after has {len(after)} – only the common ones are compared.")
    lines += ["", f"{'feature':<34}{'wrong before':>16}{'wrong after':>16}{'fixed':>8}{'broken':>8}   verdict",
              "-" * 96]

    details = []
    for feature in FEATURES:
        fixed, broken = [], []
        for k in common:
            wb, wa = not ok_before[k][feature], not ok_after[k][feature]
            truth = f"manual {manual[k][feature]}  " if feature in manual[k] else ""
            text = (f"  {label(k):24} {truth}before {shown(before[k], manual[k], feature)}"
                    f"  after {shown(after[k], manual[k], feature)}")
            if wb and not wa:
                fixed.append(text)
            elif wa and not wb:
                broken.append(text)
        wrong_before = sum(not ok_before[k][feature] for k in common)
        wrong_after = sum(not ok_after[k][feature] for k in common)
        verdict = "better" if wrong_after < wrong_before else ("WORSE" if wrong_after > wrong_before else "same")
        if broken and verdict == "better":
            verdict = "better, but check broken"
        lines.append(f"{feature:<34}{wrong_before:>7} ({pct(wrong_before)}){wrong_after:>7} ({pct(wrong_after)})"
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
