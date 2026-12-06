"""
Podgląd preprocessingu nonogramów Logi / LogiMix krok po kroku.

Dla każdego skanu tworzy sekcję w jednym pliku HTML: obrazy kolejnych etapów
z zaznaczonym tym, co program w danym momencie wykrył.

Użycie (z katalogu PuzzlesProcessor):
    python preview_nonogram.py --limit 5
    python preview_nonogram.py data/nonogram/logiMix/2022/06/14.png data/nonogram/logiMix/2022/06/21.png

Wynik: preview/nonogram_preprocessing.html (otwórz w przeglądarce).
"""

import argparse
import base64
import html
import os

import cv2
import numpy as np

from processors.common.components import find_components
from processors.nonogram.logi.clue_sequences import (
    COLUMNS,
    ROWS,
    compute_cell_bounds,
    find_grid_lines,
)
from processors.nonogram.logi.grid_detection import (
    find_grid_corner_points,
    find_lowest_point,
    find_rightmost_point,
)
from processors.nonogram.logi.ocr_filename import TEMPLATES_DIR, extract_characters, read_filename
from processors.nonogram.logi.preprocessing import (
    binarize,
    compute_tilt_angle,
    extract_lowest_points_per_column,
    find_grid_component,
    find_trend_points,
    rotate_image,
)
from processors.nonogram.logi.sections_extraction import (
    columns_box,
    crop,
    id_box,
    rows_box,
    stars_box,
)
from utils import list_all_puzzle_files

OUTPUT_HTML = os.path.join("../../preview", "nonogram_preprocessing.html")

# BGR
YELLOW = (0, 220, 255)
GREEN = (0, 200, 0)
RED = (0, 0, 255)
BLUE = (255, 80, 0)
MAGENTA = (255, 0, 255)
CYAN = (255, 255, 0)
ORANGE = (0, 140, 255)
GRAY = (130, 130, 130)

AREA_COLORS = {"stars": MAGENTA, "columns": CYAN, "rows": ORANGE, "id": GREEN}
STAR_MIN, STAR_MAX = 80, 155          # jak w ocr_misc.detect_difficulty_from_stars


# --------------------------------------------------------------------------- #
# Etapy – każdy zwraca listę (tytuł, opis, obraz)
# --------------------------------------------------------------------------- #

def preview_file(path):
    steps = []
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(path)
    h, w = img.shape[:2]

    # 1. Oryginał
    steps.append((
        "1. Oryginalny skan",
        f"Rozmiar {w}×{h}.",
        img.copy(),
    ))

    # 2. Binaryzacja, siatka i jej dolna krawędź -> kąt
    bin_img = binarize(img)
    grid0 = find_grid_component(bin_img)
    line_points = extract_lowest_points_per_column(grid0)
    lowest_left, lowest_right = find_trend_points(line_points)
    angle = compute_tilt_angle(lowest_left, lowest_right)

    vis = _gray_to_bgr(bin_img)
    _paint_pixels(vis, grid0, YELLOW)
    for p, col in [(lowest_left, GREEN), (lowest_right, RED)]:
        if p is not None:
            cv2.circle(vis, p, 18, col, -1)
    if lowest_left is not None:
        cv2.line(vis, lowest_left, lowest_right, RED, 4)
    steps.append((
        "2. Binaryzacja, siatka i jej dolna krawędź → kąt przechylenia",
        f"Biały = tusz (linie, cyfry). Żółta: siatka (najszersza spójna składowa). "
        f"Zielony/czerwony punkt: najniższe punkty siatki z 20 skrajnych lewych/prawych kolumn, "
        f"czyli końce dolnej krawędzi. Punkty: {lowest_left} → {lowest_right}, kąt = {angle:.3f}° "
        f"({'obraz uznany za prosty, |kąt| < 0.1°' if angle == 0 else 'obraz zostanie obrócony'}).",
        vis,
    ))

    # 3. Pełny obraz: obrót, binaryzacja, siatka, punkty, obszary
    bin_full = binarize(rotate_image(img, angle))
    grid = find_grid_component(bin_full)
    start, left_then_high, high_then_left = find_grid_corner_points(grid)
    lowest = find_lowest_point(grid)
    rightmost = find_rightmost_point(grid)

    boxes = {
        "stars": stars_box(start, left_then_high, high_then_left),
        "columns": columns_box(left_then_high, high_then_left, rightmost),
        "rows": rows_box(left_then_high, high_then_left, lowest),
        "id": id_box(bin_full, grid),
    }

    vis = _gray_to_bgr(bin_full)
    _paint_pixels(vis, grid, YELLOW)
    for p, col in [(start, GREEN), (left_then_high, RED), (high_then_left, BLUE)]:
        cv2.circle(vis, p, 14, col, -1)
    for (x, y), col in [(lowest, GRAY), (rightmost, GRAY)]:
        cv2.circle(vis, (x, y), 14, col, -1)
    steps.append((
        "3. Wyprostowany obraz: siatka i punkty charakterystyczne",
        f"Żółta: siatka razem z liniami wskazówek (największa pozioma składowa). "
        f"🟢 start {start} = (x czerwonego, y niebieskiego); "
        f"🔴 skrajnie lewy, potem najwyższy {left_then_high}; "
        f"🔵 najwyższy, potem skrajnie lewy {high_then_left}; "
        f"szare: najniższy {lowest} i skrajnie prawy {rightmost} punkt siatki.",
        vis,
    ))

    vis = _gray_to_bgr(bin_full)
    for name, box in boxes.items():
        if box is not None:
            _thick_rect(vis, box, AREA_COLORS[name])
            big = box[3] - box[1] > 150
            label_pos = (box[0] + 10, box[1] + 60) if big else (box[0], box[1] - 15)
            cv2.putText(vis, name, label_pos, cv2.FONT_HERSHEY_SIMPLEX, 2, AREA_COLORS[name], 5)
    steps.append((
        "4. Wycinane obszary",
        "Fioletowy: gwiazdki (trudność). Turkusowy: wskazówki kolumn. "
        "Pomarańczowy: wskazówki wierszy. Zielony: ID pod siatką"
        + (" — <b>nie znaleziono</b>." if boxes["id"] is None else "."),
        vis,
    ))

    # 5. Gwiazdki
    stars = crop(bin_full, boxes["stars"])
    vis = _gray_to_bgr(stars)
    comps, _ = find_components(stars)
    counted = 0
    for c in comps:
        ok = STAR_MIN <= c.w <= STAR_MAX and STAR_MIN <= c.h <= STAR_MAX
        counted += ok
        if ok or c.area > 50:
            cv2.rectangle(vis, (c.x, c.y), (c.x_max, c.y_max), GREEN if ok else GRAY, 3 if ok else 1)
    steps.append((
        "5. Obszar gwiazdek → trudność",
        f"Zielone ramki: składowe o szerokości i wysokości {STAR_MIN}–{STAR_MAX} px, liczone jako gwiazdki. "
        f"Szare: większe kawałki odrzucone przez rozmiar. Trudność = {float(counted)}.",
        vis,
    ))

    # 6. ID
    if boxes["id"] is not None:
        id_img = crop(bin_full, boxes["id"])
        vis = _gray_to_bgr(id_img)
        comps, _ = find_components(id_img)
        chars = sorted((c for c in comps if c.area >= 20), key=lambda c: c.x)
        for i, c in enumerate(chars, start=1):
            cv2.rectangle(vis, (c.x, c.y), (c.x_max, c.y_max), GREEN, 2)
            cv2.putText(vis, str(i), (c.x, max(15, c.y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, RED, 2)
        if os.path.isdir(TEMPLATES_DIR):
            filename = read_filename(id_img)
        else:
            filename = f"(brak szablonów w {TEMPLATES_DIR} – OCR pominięty)"
        steps.append((
            "6. Obszar ID → nazwa zagadki",
            f"Ramki: {len(extract_characters(id_img))} znaków (składowe ≥ 20 px, od lewej). "
            f"Każdy znak jest skalowany do wspólnego rozmiaru i porównywany z szablonami (MSE). "
            f"Pierwszy znak jest zawsze 'o'. Odczyt: <b>{html.escape(str(filename))}</b>.",
            vis,
        ))

    # 7–8. Wskazówki kolumn i wierszy
    for axis, name in [(COLUMNS, "columns"), (ROWS, "rows")]:
        area = crop(bin_full, boxes[name])
        steps.append(_preview_clue_area(area, axis))

    return steps


def _preview_clue_area(area, axis):
    lines_img = np.ascontiguousarray(area.T) if axis.transpose else area
    groups, missing = find_grid_lines(lines_img, axis)
    bounds = compute_cell_bounds(groups, axis.include_lines)

    vis = _gray_to_bgr(lines_img)
    overlay = vis.copy()
    for i, (a, b) in enumerate(bounds):
        cv2.rectangle(overlay, (a, 0), (b, vis.shape[0] - 1), CYAN if i % 2 == 0 else ORANGE, -1)
    vis = cv2.addWeighted(overlay, 0.25, vis, 0.75, 0)
    missing_xs = []
    for g in groups:
        if any(abs(float(np.median(g)) - m) <= axis.group_tolerance + 1 for m in missing):
            x = int(np.median(g))
            missing_xs.append(x)
            cv2.line(vis, (x, 0), (x, vis.shape[0] - 1), RED, 5)
        else:
            for x in g:
                cv2.line(vis, (x, 0), (x, vis.shape[0] - 1), YELLOW, 1)
    if axis.transpose:
        vis = np.ascontiguousarray(vis.swapaxes(0, 1))
    for x in missing_xs:
        pos = (8, x - 10) if axis.transpose else (x + 8, 30)
        cv2.putText(vis, "brak", pos, cv2.FONT_HERSHEY_SIMPLEX, 0.9, RED, 2)

    what = "kolumn" if axis is COLUMNS else "wierszy"
    line_word = "pionowe" if axis is COLUMNS else "poziome"
    return (
        f"{7 if axis is COLUMNS else 8}. Wskazówki {what} → podział na komórki",
        f"Żółte: wykryte {line_word} linie siatki ({len(groups)}), czerwone: linie brakujące, odtworzone "
        f"z regularnego odstępu ({len(missing)}). Kolorowe pasy: {len(bounds)} komórek, z każdej "
        f"odczytywane są cyfry. Komórki {'obejmują' if axis.include_lines else 'nie obejmują'} linii siatki.",
        vis,
    )


# --------------------------------------------------------------------------- #
# Rysowanie i HTML
# --------------------------------------------------------------------------- #

def _gray_to_bgr(img):
    return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)


def _paint_pixels(vis, pixels_yx, color):
    if pixels_yx:
        ys, xs = zip(*pixels_yx)
        vis[list(ys), list(xs)] = color


def _thick_rect(vis, box, color):
    t = max(3, vis.shape[1] // 300)
    cv2.rectangle(vis, (box[0], box[1]), (box[2] - 1, box[3] - 1), color, t)


def _to_data_uri(img, max_width=1100):
    h, w = img.shape[:2]
    if w > max_width:
        img = cv2.resize(img, (max_width, int(h * max_width / w)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".png", img)
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def build_html(previews):
    parts = [
        "<!DOCTYPE html><html lang='pl'><head><meta charset='utf-8'>",
        "<title>Nonogram – podgląd preprocessingu</title><style>",
        "body{font-family:system-ui,sans-serif;max-width:1200px;margin:24px auto;padding:0 16px;"
        "background:#f6f6f4;color:#222}",
        "h1{font-size:22px}h2{font-size:18px;margin-top:40px;border-bottom:2px solid #ccc;padding-bottom:6px}",
        "h3{font-size:15px;margin:22px 0 4px}p{margin:4px 0 10px;line-height:1.45;font-size:14px}",
        "img{max-width:100%;border:1px solid #bbb;background:#000;image-rendering:auto}",
        "nav a{margin-right:12px}.err{color:#b00}",
        "</style></head><body><h1>Nonogram (Logi/LogiMix) – preprocessing krok po kroku</h1><nav>",
    ]
    parts += [f"<a href='#f{i}'>{html.escape(os.path.basename(p))}</a>" for i, (p, _) in enumerate(previews)]
    parts.append("</nav>")

    for i, (path, steps) in enumerate(previews):
        parts.append(f"<h2 id='f{i}'>{html.escape(path)}</h2>")
        if isinstance(steps, Exception):
            parts.append(f"<p class='err'>Błąd: {html.escape(repr(steps))}</p>")
            continue
        for title, desc, img in steps:
            parts.append(f"<h3>{html.escape(title)}</h3><p>{desc}</p><img src='{_to_data_uri(img)}'>")

    parts.append("</body></html>")
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="pliki PNG; domyślnie pierwsze pliki z data/nonogram/logiMix")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--out", default=OUTPUT_HTML)
    args = parser.parse_args()

    paths = args.paths or list_all_puzzle_files("nonogram", "../../data/nonogram", ["logiMix"])[:args.limit]

    previews = []
    for path in paths:
        print("Preview:", path)
        try:
            previews.append((path, preview_file(path)))
        except Exception as e:
            print("  ERROR:", e)
            previews.append((path, e))

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(build_html(previews))
    print("Saved:", args.out)


if __name__ == "__main__":
    main()
