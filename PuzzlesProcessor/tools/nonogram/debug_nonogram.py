"""
Debug run of the Logi / LogiMix nonogram pipeline for ONE image.

Usage (from the PuzzlesProcessor folder):
    python debug_nonogram.py data/nonogram/logi/2023/10/13.png

What it does:
  - runs the pipeline with debug=True (prints intermediate values
    and saves intermediate images to output/...),
  - prints the recognized sequences with their index and sum,
    so they are easy to compare with the scan,
  - prints the validation errors and where the debug images are.
"""

import sys

from processors.nonogram.logi.pipeline import process_single_logi_nonogram


def print_sequences(title, sequences):
    print(f"\n{title} ({len(sequences)}):")
    for i, seq in enumerate(sequences, start=1):
        print(f"  {i:3d}: {' '.join(map(str, seq)) or '(empty)':<40} sum={sum(seq)}")
    print(f"  total = {sum(map(sum, sequences))}")


def main(path):
    print("=" * 70)
    print("PIPELINE OUTPUT (debug=True)")
    print("=" * 70)
    result = process_single_logi_nonogram(path, debug=True)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"file:       {path}")
    print(f"filename:   {result['filename']}")
    print(f"difficulty: {result['difficulty']}")
    print(f"size:       {result['height']} rows × {result['width']} columns")

    print_sequences("COLUMNS (left → right, numbers top → bottom)", result["columnSequences"])
    print_sequences("ROWS (top → bottom, numbers left → right)", result["rowSequences"])

    validation = result["validation"]
    print("\nVALIDATION:", "OK" if validation["valid"] else "WRONG")
    for err in validation["errors"]:
        print("  -", err)

    out = result["output_dir"]
    print(f"\nDebug images: {out}")
    print("  *_step2_binary.png, *_step5_trend_points.png  – tilt detection")
    print("  *_full_step_corner_points.png                 – grid corner points")
    print("  OCR/stars_area.png, columns_area.png, rows_area.png, id_area.png")
    print("  OCR/columns/vertical_lines_missing_debug.png  – column lines (red = reconstructed)")
    print("  OCR/rows/horizontal_lines_missing_debug.png   – row lines (red = reconstructed)")
    print("  OCR/columns/<i>/column.png + digits/          – one column cell and its digits")
    print("  OCR/rows/<i>/row.png + digits/                – one row cell and its digits")
    print("  (cell folders are numbered from 0, the lists above from 1)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python debug_nonogram.py <path to png>")
    main(sys.argv[1])
