import os

def extract_filename(path):
    base = os.path.basename(path)        # Zadanie_logiczne_48_-Hitori_4_x_4.png
    name = os.path.splitext(base)[0]     # Zadanie_logiczne_48_-Hitori_4_x_4
    return name

def extract_puzzle_id(filename):
    parts = filename.split("_")
    if len(parts) < 3:
        return None
    return parts[2]   # number between 2nd and 3rd "_" char

import csv

def load_number_to_difficulty_map(path):
    mapping = {}
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter=" ")
        for row in reader:
            num = row["number"].strip()
            diff = float(row["difficulty"])
            mapping[num] = diff
    return mapping

DIFFICULTY_MAP = load_number_to_difficulty_map(
    "data/hitori/pazyl/hitori_number_to_difficulty_manual_08_08_2026.csv"
)
