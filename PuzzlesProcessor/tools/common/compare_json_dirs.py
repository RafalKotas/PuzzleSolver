"""
Porównuje dwa katalogi z wygenerowanymi JSON-ami (przed i po zmianie kodu).

Użycie:
    1. przed podmianą kodu:  skopiuj nonogram_ocr_generated -> nonogram_ocr_generated_before
    2. podmień kod, puść batch
    3. python compare_json_dirs.py nonogram_ocr_generated_before nonogram_ocr_generated
"""

import json
import os
import sys


def load_dir(path):
    data = {}
    for name in sorted(os.listdir(path)):
        if name.endswith(".json"):
            with open(os.path.join(path, name), encoding="utf-8") as f:
                data[name] = json.load(f)
    return data


def main(before_dir, after_dir):
    before, after = load_dir(before_dir), load_dir(after_dir)
    same = 0

    for name in sorted(before.keys() | after.keys()):
        if name not in after:
            print(f"ONLY BEFORE: {name}")
        elif name not in before:
            print(f"ONLY AFTER:  {name}")
        elif before[name] != after[name]:
            print(f"DIFFERENT:   {name}")
            for key in before[name].keys() | after[name].keys():
                b, a = before[name].get(key), after[name].get(key)
                if b != a:
                    print(f"    {key}:\n      before: {b}\n      after:  {a}")
        else:
            same += 1

    print(f"\nIdentical: {same} / {len(before.keys() | after.keys())}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
