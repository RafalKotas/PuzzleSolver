import csv
from collections import defaultdict

def convert_tab_table_to_csv(input_path, output_path):
    """
    Converts the tab-separated result table (with warnings inside)
    into a clean, proper CSV file.
    Removes lines like 'libpng warning: bKGD: invalid'.
    """

    clean_lines = []

    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")

            # skip warnings
            if "libpng warning" in line:
                continue

            # skip empty lines
            if not line.strip():
                continue

            clean_lines.append(line)

    # Now convert tab-separated → comma-separated
    rows = []
    for line in clean_lines:
        # split by tabs
        parts = [p.strip() for p in line.split("\t")]

        # ignore malformed lines
        if len(parts) < 12:
            continue

        rows.append(parts)

    # Write proper CSV
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for row in rows:
            writer.writerow(row)

    print(f"[OK] Clean CSV saved to: {output_path}")

# ------------------------------------------------------------
# 1. PARSE A LINE FROM THE PSEUDO-CSV
# ------------------------------------------------------------
def parse_results_line(line):
    tokens = []
    i = 0
    n = len(line)

    while i < n:
        if line[i] == '"':
            # quoted field
            j = i + 1
            while j < n and line[j] != '"':
                j += 1
            tokens.append(line[i+1:j].strip())
            i = j + 1
        elif line[i].isspace():
            i += 1
        else:
            # unquoted field
            j = i
            while j < n and not line[j].isspace():
                j += 1
            tokens.append(line[i:j].strip())
            i = j

    return tokens

# ------------------------------------------------------------
# 2. CONVERT PSEUDO-CSV → REAL CSV
# ------------------------------------------------------------
def convert_results_to_csv(input_path, output_path):
    with open(input_path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\n") for line in f]

    header_raw = parse_results_line(lines[0])
    header = [h.strip() for h in header_raw]

    rows = []
    for line in lines[1:]:
        if not line.strip():
            continue
        fields = parse_results_line(line)
        fields = [f.strip() for f in fields]
        rows.append(fields)

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    print(f"[OK] Converted pseudo-CSV → CSV: {output_path}")

# ------------------------------------------------------------
# 3. LOAD THE REAL CSV
# ------------------------------------------------------------
def load_results_csv(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows

# ------------------------------------------------------------
# 4. LOAD MANUAL FILENAME MAPPING
# ------------------------------------------------------------
def load_manual_filenames(csv_path):
    mapping = {}
    with open(csv_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("year"):
                continue

            parts = line.split()
            if len(parts) < 3:
                continue

            year, month, puzzle_id = parts[:3]
            correct_filename = parts[3] if len(parts) >= 4 else None

            mapping[(year, month, puzzle_id)] = correct_filename

    return mapping

# ------------------------------------------------------------
# 5. EXTRACT YEAR/MONTH FROM PATH
# ------------------------------------------------------------
def extract_year_month_from_path(path):
    # normalize separators
    norm = path.replace("\\", "/")
    parts = norm.split("/")
    # expected structure:
    # data/slitherlink/logiMix/<year>/<month>/<puzzle>.png
    # so year = parts[-3], month = parts[-2]
    if len(parts) >= 3:
        year = parts[-3]
        month = parts[-2]
    else:
        year = None
        month = None
    return year, month

# ------------------------------------------------------------
# 6. COMPARE CHARS IN FILENAME
# ------------------------------------------------------------
def compare_filenames(detected, manual):
    diffs = []
    if detected is None or manual is None:
        return diffs

    min_l = min(len(detected), len(manual))
    for i in range(min_l):
        if detected[i] != manual[i]:
            diffs.append((i, detected[i], manual[i]))
    return diffs

# ------------------------------------------------------------
# 7. GENERATE REPORT
# ------------------------------------------------------------
def generate_report(results_csv_path, manual_mapping):
    rows = load_results_csv(results_csv_path)

    wrong_sizes = []
    wrong_filename_len = []
    wrong_filename_range = []
    wrong_consistency = []

    digit_mismatch_stats = defaultdict(int)

    for row in rows:
        path = row["path"]
        size_ok = row["size_ok"] == "True"
        filename = row["filename"]
        filename_len_ok = row["filename_len_ok"] == "True"
        filename_range_ok = row["filename_range_ok"] == "True"
        filename_consistency = row["filename_consistency"] == "True"

        puzzle_id = row["puzzle_id"]
        year, month = extract_year_month_from_path(path)

        manual_filename = manual_mapping.get((year, month, puzzle_id), None)

        if not size_ok:
            wrong_sizes.append(path)

        if not filename_len_ok:
            wrong_filename_len.append(path)

        if not filename_range_ok:
            wrong_filename_range.append(path)

        if not filename_consistency and manual_filename is not None:
            diffs = compare_filenames(filename, manual_filename)
            wrong_consistency.append((path, filename, manual_filename, diffs))

            for (_, det, man) in diffs:
                digit_mismatch_stats[(det, man)] += 1

    out = ["=== WRONG SIZES ==="]

    out.extend(wrong_sizes)
    out.append("")

    out.append("=== WRONG FILENAME LENGTH ===")
    out.extend(wrong_filename_len)
    out.append("")

    out.append("=== WRONG FILENAME RANGE ===")
    out.extend(wrong_filename_range)
    out.append("")

    out.append("=== WRONG FILENAME CONSISTENCY ===")
    for (path, det, man, diffs) in wrong_consistency:
        out.append(path)
        for (idx, d, m) in diffs:
            out.append(f"  {idx}: is {d} should be {m}")
        out.append("")
    out.append("")

    out.append("=== DIGIT MISMATCH STATS ===")
    for (det, man), cnt in sorted(digit_mismatch_stats.items(), key=lambda x: -x[1]):
        out.append(f"{det} -> {man}: {cnt}")
    out.append("")

    return "\n".join(out)

# ------------------------------------------------------------
# 8. MAIN FUNCTION — EVERYTHING TOGETHER
# ------------------------------------------------------------
def save_report_to_file():
    pseudo_csv = "data/slitherlink/logiMix/results.csv"
    proper_csv = "data/slitherlink/logiMix/results_corrected.csv"
    manual_csv = "data/slitherlink/logiMix/slitherlink_year_month_puzzle_id_filenames_manual.csv"
    report_path = "data/slitherlink/logiMix/analysis_report.txt"

    # NEW: convert tab-table → proper CSV
    convert_tab_table_to_csv(pseudo_csv, proper_csv)

    manual_mapping = load_manual_filenames(manual_csv)
    report = generate_report(proper_csv, manual_mapping)

    print(report)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"[OK] Report saved to: {report_path}")