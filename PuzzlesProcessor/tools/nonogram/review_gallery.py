"""
Review gallery for Logi / LogiMix nonograms: difficulty, filename and dimensions.

Creates review/index.html - one puzzle at a time, with arrows to go left / right.
Puzzles are ordered by: source -> year -> month -> puzzle number.

For every puzzle the page shows:
  - the whole scan (click = open the original in a new tab),
  - the stars area (-> difficulty) and the ID area (-> filename), enlarged,
  - the detected values in editable fields: difficulty, filename, height, width.

You check the values, correct the wrong ones and press Enter (= "all OK, next").
Your work is kept in the browser (localStorage) and can be exported at any time
to a CSV table:
    source,year,month,puzzle_no,difficulty,filename,height,width,reviewed,corrected
"corrected" lists the fields you changed (e.g. "filename;width").

Detected values come from the same functions as the pipeline
(preprocess_image, extract_areas, detect_difficulty_from_stars, read_filename,
read_clue_sequences). They are cached in review/cache.json, so a second run only
processes new or changed scans. Nothing outside review/ is written.

Usage (from the PuzzlesProcessor folder):
    python -m tools.nonogram.review_gallery                                # all logi + logiMix
    python -m tools.nonogram.review_gallery --jobs 6                       # parallel processes (default: CPUs - 1)
    python -m tools.nonogram.review_gallery --source logi --year 2023 --month 11
    python -m tools.nonogram.review_gallery --sample 200 --seed 1          # 200 random scans
    python -m tools.nonogram.review_gallery --no-run                       # rebuild the page from the cache only

The file selection options (--source --year --month --puzzle --sample --seed --limit)
are the same as in batch_runner.py. With a selection, the page and
nonogram_features_detected.csv contain only the selected scans; run once without
filters (e.g. with --no-run) to get the full CSV back.

Keys on the page:
    <- / ->   previous / next puzzle
    Enter     mark as reviewed (with current values) and go to the next one
    Esc       leave an input field (so arrows navigate again)
"""

import argparse
import contextlib
import html
import io
import json
import os
import re
from concurrent.futures import ProcessPoolExecutor, as_completed

import cv2

from processors.common.file_selection import add_filter_arguments, filter_from_args, select_files
from utils import list_all_puzzle_files

DATA_ROOT = os.path.join("data", "nonogram")
SOURCES = ("logi", "logiMix")
OUT_DIR = "review"
CACHE_VERSION = 4


# ---------------------------------------------------------------------------
# Listing and ordering
# ---------------------------------------------------------------------------

def list_puzzles(file_filter=None):
    """
        Scans as dicts with source / year / month / puzzle_no / path, in review order
        (source -> year -> month -> puzzle number). Only files laid out as
        <source>/<year>/<month>/<no>.png are taken.
    """
    paths = [p.replace("\\", "/") for p in list_all_puzzle_files("nonogram", DATA_ROOT, list(SOURCES))]
    return [{"path": f.path, "source": f.source, "year": f.year, "month": f.month, "puzzle_no": f.puzzle_no}
            for f in select_files(paths, list(SOURCES), file_filter)
            if f.year and f.month]


def puzzle_tag(it):
    return f"{it['source']}_{it['year']}_{it['month']}_{it['puzzle_no']}"


# ---------------------------------------------------------------------------
# Detection (runs in worker processes)
# ---------------------------------------------------------------------------

AREA_PREVIEW_MAX = 1000     # px – longer side of the rows / columns previews


def shrink(img, max_side):
    """Scales the image down so that its longer side is at most max_side px."""
    h, w = img.shape[:2]
    k = max_side / max(h, w)
    return cv2.resize(img, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA) if k < 1 else img


def to_paper(area):
    """Binary area (ink = white) -> black ink on white paper, easier to read."""
    return 255 - area


def detect_one(path, tag, out_dir, thumb_width):
    """
        Runs the pipeline steps for one scan and saves the review images.
        Returns a dict with the detected values (or an error message).
    """
    from processors.common.debug_images import DebugImages
    from processors.nonogram.logi.clue_sequences import COLUMNS, ROWS, read_clue_sequences
    from processors.nonogram.logi.ocr_filename import read_filename
    from processors.nonogram.logi.ocr_misc import detect_difficulty_from_stars
    from processors.nonogram.logi.pipeline import extract_areas
    from processors.nonogram.logi.preprocessing import preprocess_image
    from processors.nonogram.logi.sections_extraction import grow_id_area, id_box

    result = {"mtime": os.path.getmtime(path), "version": CACHE_VERSION,
              "difficulty": None, "filename": None, "height": None, "width": None,
              "error": None, "thumb": None, "stars": None, "id": None, "id_added": None,
              "rows": None, "columns": None, "row_sum": None, "col_sum": None}

    img = cv2.imread(path)
    if img is None:
        result["error"] = "cannot read the image"
        return result

    # Thumbnail of the original scan (always, even if detection fails)
    thumb_rel = f"thumbs/{tag}.jpg"
    h, w = img.shape[:2]
    thumb = cv2.resize(img, (thumb_width, int(h * thumb_width / w)), interpolation=cv2.INTER_AREA) \
        if w > thumb_width else img
    cv2.imwrite(os.path.join(out_dir, thumb_rel), thumb, [cv2.IMWRITE_JPEG_QUALITY, 85])
    result["thumb"] = thumb_rel

    off = DebugImages("", enabled=False)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            bin_full, grid = preprocess_image(img, "x", off)
            areas = extract_areas(bin_full, grid, "x", off)

            for name in ("stars", "id"):
                area = areas.get(name)
                if area is not None and area.size:
                    rel = f"crops/{tag}_{name}.png"
                    cv2.imwrite(os.path.join(out_dir, rel), to_paper(area))
                    result[name] = rel

            difficulty = detect_difficulty_from_stars(areas["stars"])
            if isinstance(difficulty, float) and difficulty.is_integer():
                difficulty = int(difficulty)               # 4.0 -> 4
            result["difficulty"] = difficulty

            # Pixels added to the ID characters by grow_id_area – drawn blue in filename_gallery
            box = id_box(bin_full, grid)
            if box is not None and areas.get("id") is not None:
                _, added = grow_id_area(bin_full, box, return_added=True)
                rel = f"crops/{tag}_id_added.png"
                cv2.imwrite(os.path.join(out_dir, rel), added.astype("uint8") * 255)
                result["id_added"] = rel
            result["filename"] = read_filename(areas["id"], off) if areas["id"] is not None else None
            # Clue areas: small previews for problems_gallery
            for name in ("rows", "columns"):
                area = areas.get(name)
                if area is not None and area.size:
                    rel = f"crops/{tag}_{name}.jpg"
                    cv2.imwrite(os.path.join(out_dir, rel), shrink(to_paper(area), AREA_PREVIEW_MAX),
                                [cv2.IMWRITE_JPEG_QUALITY, 80])
                    result[name] = rel

            column_seqs = read_clue_sequences(areas["columns"], COLUMNS, off)
            row_seqs = read_clue_sequences(areas["rows"], ROWS, off)
            result["width"] = len(column_seqs)
            result["height"] = len(row_seqs)
            # sums of all clue numbers – equal in a correctly read puzzle
            result["col_sum"] = int(sum(sum(s) for s in column_seqs))
            result["row_sum"] = int(sum(sum(s) for s in row_seqs))
    except Exception as e:
        result["error"] = f"{type(e).__name__}: {e}"
    return result


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

def load_cache(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(path, cache):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=0)
    os.replace(tmp, path)


def is_fresh(entry, path, out_dir):
    if not entry or entry.get("version") != CACHE_VERSION:
        return False
    if entry.get("mtime") != os.path.getmtime(path):
        return False
    return all(entry.get(k) is None or os.path.exists(os.path.join(out_dir, entry[k]))
               for k in ("thumb", "stars", "id", "id_added", "rows", "columns"))


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

CSS = """
*{box-sizing:border-box}
body{font-family:system-ui,sans-serif;margin:0;background:#1d1f22;color:#ddd;height:100vh;display:flex;flex-direction:column}
header{background:#2a2d31;padding:8px 14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;border-bottom:1px solid #444}
header .pos{font-weight:600;color:#fff;min-width:110px}
button,select{background:#3a3e44;color:#ddd;border:1px solid #555;border-radius:4px;padding:5px 10px;cursor:pointer;font-size:13px}
button:hover{background:#4a4f56}
button.primary{background:#3c8d4f;border-color:#3c8d4f;color:#fff}
.bar{flex:1;height:6px;background:#3a3e44;border-radius:3px;min-width:120px;overflow:hidden}
.bar div{height:100%;background:#3c8d4f}
main{flex:1;display:flex;min-height:0}
#scan{flex:1;display:flex;align-items:center;justify-content:center;padding:10px;min-width:0;background:#141517}
#scan img{max-width:100%;max-height:100%;object-fit:contain;background:#fff;cursor:zoom-in}
aside{width:430px;padding:14px;overflow:auto;border-left:1px solid #444;background:#232528}
h2{margin:0 0 4px;font-size:18px;color:#fff}
.path{font-size:12px;color:#999;margin-bottom:12px;word-break:break-all}
.crop{background:#fff;border-radius:4px;padding:6px;margin:4px 0 12px;text-align:center}
.crop img{max-width:100%;max-height:170px;image-rendering:auto}
.lbl{font-size:12px;color:#aaa;text-transform:uppercase;letter-spacing:.04em}
table{width:100%;border-collapse:collapse;margin:6px 0 10px}
td{padding:4px 2px;font-size:14px}
td:first-child{color:#aaa;width:95px}
input{width:100%;background:#1d1f22;color:#fff;border:1px solid #555;border-radius:4px;padding:6px 8px;font-size:16px;font-family:ui-monospace,monospace}
input.changed{border-color:#e8a33d;background:#3a2f1c}
.det{font-size:12px;color:#888;padding-left:6px;white-space:nowrap}
.status{padding:6px 10px;border-radius:4px;margin:8px 0;font-size:13px}
.status.todo{background:#3a3e44}.status.ok{background:#264d31;color:#bff0c8}.status.fix{background:#4d3a1c;color:#ffd9a0}
.err{background:#4d2222;color:#f6b3b3;padding:6px 10px;border-radius:4px;font-size:13px;margin-bottom:10px}
.help{font-size:12px;color:#888;line-height:1.6;margin-top:14px}
kbd{background:#3a3e44;border:1px solid #555;border-radius:3px;padding:0 5px;font-size:11px}
"""

JS = r"""
const KEY = 'nonogram_review_v1';
const FIELDS = ['difficulty', 'filename', 'height', 'width'];
let state = {};
try { state = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { state = {}; }
let idx = 0, view = [];

function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
function str(v) { return v === null || v === undefined ? '' : String(v); }
function esc(v) { return str(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
function current(p) {                       // values to show / export: corrected or detected
  const s = state[p.path];
  const v = {};
  FIELDS.forEach(f => v[f] = s && s.values && f in s.values ? s.values[f] : str(p[f]));
  return v;
}
function changedFields(p, v) { return FIELDS.filter(f => str(v[f]) !== str(p[f])); }

function buildFilter() {
  const sel = document.getElementById('group');
  const groups = [...new Set(DATA.map(p => `${p.source} ${p.year}/${p.month}`))];
  sel.innerHTML = '<option value="">all</option>' + groups.map(g => `<option>${g}</option>`).join('');
}
function applyFilter(keepPath) {
  const g = document.getElementById('group').value;
  const todo = document.getElementById('todo').checked;
  view = DATA.filter(p => (!g || `${p.source} ${p.year}/${p.month}` === g)
                       && (!todo || !(state[p.path] && state[p.path].reviewed)));
  idx = Math.max(0, view.findIndex(p => p.path === keepPath));
  render();
}

function render() {
  const done = DATA.filter(p => state[p.path] && state[p.path].reviewed).length;
  document.getElementById('progress').style.width = (100 * done / DATA.length) + '%';
  document.getElementById('counts').textContent = `${done} / ${DATA.length} reviewed`;
  const box = document.getElementById('panel'), scan = document.getElementById('scan');
  if (!view.length) { box.innerHTML = '<p>Nothing to show.</p>'; scan.innerHTML = '';
                      document.getElementById('pos').textContent = '0 / 0'; return; }
  const p = view[idx], v = current(p), s = state[p.path] || {};
  document.getElementById('pos').textContent = `${idx + 1} / ${view.length}`;
  scan.innerHTML = p.thumb ? `<a href="${p.original}" target="_blank"><img src="${p.thumb}"></a>` : '<p>(no image)</p>';

  const ch = changedFields(p, v);
  const status = s.reviewed ? (ch.length ? `<div class="status fix">Reviewed – corrected: ${ch.join(', ')}</div>`
                                        : '<div class="status ok">Reviewed – all OK</div>')
                            : '<div class="status todo">Not reviewed yet</div>';
  const crop = (name, label) => `<div class="lbl">${label}</div>` +
      (p[name] ? `<div class="crop"><img src="${p[name]}"></div>` : '<div class="crop" style="color:#900">(no area)</div>');
  const row = (f, label) => `<tr><td>${label}</td><td><input id="f_${f}" data-f="${f}" value="${esc(v[f])}"
        class="${ch.includes(f) ? 'changed' : ''}"></td><td class="det">det: ${esc(p[f]) || '–'}</td></tr>`;

  box.innerHTML = `<h2>${p.source} ${p.year}/${p.month} · no. ${p.puzzle_no}</h2>
    <div class="path">${p.path}</div>
    ${p.error ? `<div class="err">${esc(p.error)}</div>` : ''}
    ${crop('stars', 'Stars → difficulty')}
    ${crop('id', 'ID → filename')}
    <table>${row('difficulty', 'difficulty')}${row('filename', 'filename')}${row('height', 'height (rows)')}${row('width', 'width (cols)')}</table>
    ${status}
    <button class="primary" onclick="accept()">✓ OK, next (Enter)</button>
    <button onclick="resetOne()">reset to detected</button>
    <div class="help"><kbd>←</kbd> <kbd>→</kbd> previous / next · <kbd>Enter</kbd> mark reviewed and go next ·
      <kbd>Esc</kbd> leave a field · changed fields are orange · click the scan to open it in full size</div>`;

  box.querySelectorAll('input').forEach(inp => inp.addEventListener('input', () => {
    const st = state[p.path] = state[p.path] || {};
    st.values = st.values || {};
    st.values[inp.dataset.f] = inp.value.trim();
    inp.classList.toggle('changed', str(st.values[inp.dataset.f]) !== str(p[inp.dataset.f]));
    save();
  }));
}

function go(d) { if (!view.length) return; idx = Math.min(view.length - 1, Math.max(0, idx + d)); render(); }
function accept() {
  const p = view[idx]; if (!p) return;
  const st = state[p.path] = state[p.path] || {};
  st.values = current(p); st.reviewed = true; save();
  if (document.getElementById('todo').checked) {        // reviewed one disappears from the view
    const next = view[idx + 1];
    applyFilter(next ? next.path : null);
  } else go(1);
}
function resetOne() { delete state[view[idx].path]; save(); render(); }

function csvCell(x) { x = str(x); return /[",;\n]/.test(x) ? '"' + x.replace(/"/g, '""') + '"' : x; }
function exportCsv() {
  const head = ['source', 'year', 'month', 'puzzle_no', ...FIELDS, 'reviewed', 'corrected', 'path'];
  const lines = [head.join(',')];
  DATA.forEach(p => {
    const v = current(p), s = state[p.path] || {};
    lines.push([p.source, p.year, p.month, p.puzzle_no, ...FIELDS.map(f => v[f]),
                s.reviewed ? 'yes' : 'no', changedFields(p, v).join(';'), p.path].map(csvCell).join(','));
  });
  const blob = new Blob(['﻿' + lines.join('\n') + '\n'], {type: 'text/csv;charset=utf-8'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'nonogram_features.csv'; a.click();
}
function parseCsv(text) {
  const rows = []; let row = [], cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') q = false; else cell += c; }
    else if (c === '"') q = true;
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(cell); rows.push(row); row = []; cell = ''; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows;
}
function importCsv(file) {
  const r = new FileReader();
  r.onload = () => {
    const rows = parseCsv(r.result.replace(/^﻿/, ''));
    const head = rows.shift(); const col = n => head.indexOf(n);
    const byPath = Object.fromEntries(DATA.map(p => [p.path, p]));
    let n = 0;
    rows.forEach(c => {
      const p = byPath[c[col('path')]]; if (!p) return;
      const values = {}; FIELDS.forEach(f => values[f] = (c[col(f)] || '').trim());
      state[p.path] = {values, reviewed: c[col('reviewed')] === 'yes'}; n++;
    });
    save(); applyFilter(view[idx] && view[idx].path); alert(`Imported ${n} rows.`);
  };
  r.readAsText(file, 'utf-8');
}
function clearAll() { if (confirm('Forget all review work stored in this browser?')) { state = {}; save(); applyFilter(); } }

document.addEventListener('keydown', e => {
  const inInput = e.target.tagName === 'INPUT' && e.target.type !== 'checkbox';
  if (e.key === 'Escape' && inInput) { e.target.blur(); return; }
  if (e.key === 'Enter' && (inInput || e.target === document.body)) { e.preventDefault(); if (inInput) e.target.blur(); accept(); return; }
  if (inInput) return;
  if (e.key === 'ArrowLeft') go(-1);
  if (e.key === 'ArrowRight') go(1);
});
window.addEventListener('load', () => { buildFilter(); applyFilter(); });
"""


def build_html(items, cache, out_dir):
    data = []
    for it in items:
        entry = cache.get(it["path"], {})
        data.append({
            **{k: it[k] for k in ("path", "source", "year", "month", "puzzle_no")},
            "original": os.path.relpath(it["path"], out_dir).replace("\\", "/"),
            **{k: entry.get(k) for k in ("difficulty", "filename", "height", "width",
                                         "error", "thumb", "stars", "id")},
        })

    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Nonogram review</title>
<style>{CSS}</style></head><body>
<header>
  <button onclick="go(-1)">◀</button><span class="pos" id="pos"></span><button onclick="go(1)">▶</button>
  <select id="group" onchange="applyFilter()"></select>
  <label><input type="checkbox" id="todo" onchange="applyFilter(view[idx] && view[idx].path)" style="width:auto"> only not reviewed</label>
  <div class="bar"><div id="progress"></div></div><span id="counts"></span>
  <button onclick="exportCsv()">⬇ export CSV</button>
  <label><button onclick="document.getElementById('imp').click()">⬆ import CSV</button>
    <input type="file" id="imp" accept=".csv" style="display:none" onchange="importCsv(this.files[0])"></label>
  <button onclick="clearAll()">clear</button>
</header>
<main><div id="scan"></div><aside id="panel"></aside></main>
<script>const DATA = {json.dumps(data, ensure_ascii=False)};
{JS}</script></body></html>"""

    path = os.path.join(out_dir, "index.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    return path


def write_detected_csv(items, cache, out_dir):
    """Detected values only (before review) - handy for comparing later."""
    path = os.path.join(out_dir, "nonogram_features_detected.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("source,year,month,puzzle_no,difficulty,filename,height,width,row_sum,col_sum,error,path\n")
        for it in items:
            e = cache.get(it["path"], {})
            vals = [it["source"], it["year"], it["month"], it["puzzle_no"],
                    e.get("difficulty"), e.get("filename"), e.get("height"), e.get("width"),
                    e.get("row_sum"), e.get("col_sum"), e.get("error"), it["path"]]
            cells = ["" if v is None else str(v) for v in vals]
            f.write(",".join(f'"{c}"' if any(ch in c for ch in ',"\n') else c
                             for c in (c.replace('"', '""') for c in cells)) + "\n")
    return path


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=OUT_DIR)
    add_filter_arguments(parser)
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    parser.add_argument("--thumb-width", type=int, default=1400)
    parser.add_argument("--no-run", action="store_true", help="do not run detection, use the cache only")
    parser.add_argument("--force", action="store_true", help="ignore the cache and detect everything again")
    args = parser.parse_args()

    for sub in ("thumbs", "crops"):
        os.makedirs(os.path.join(args.out, sub), exist_ok=True)
    cache_path = os.path.join(args.out, "cache.json")
    cache = load_cache(cache_path)

    file_filter = filter_from_args(args)
    items = list_puzzles(file_filter)
    print(f"{len(items)} scans ({file_filter.describe()})")

    todo = [] if args.no_run else [it for it in items
                                   if args.force or not is_fresh(cache.get(it["path"]), it["path"], args.out)]
    print(f"to process: {len(todo)} (the rest from the cache)")

    if todo:
        done = 0
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            futures = {pool.submit(detect_one, it["path"], puzzle_tag(it), args.out, args.thumb_width): it
                       for it in todo}
            for fut in as_completed(futures):
                it = futures[fut]
                try:
                    cache[it["path"]] = fut.result()
                except Exception as e:                     # worker crashed completely
                    cache[it["path"]] = {"error": f"{type(e).__name__}: {e}", "version": CACHE_VERSION,
                                         "mtime": None}
                done += 1
                print(f"\r[{done}/{len(todo)}] {it['path']}".ljust(80), end="", flush=True)
                if done % 25 == 0:
                    save_cache(cache_path, cache)
        print()
        save_cache(cache_path, cache)

    errors = sum(1 for it in items if cache.get(it["path"], {}).get("error"))
    if errors:
        print(f"detection errors: {errors} (shown in red on the page)")
    print("Saved:", write_detected_csv(items, cache, args.out))
    print("Saved:", build_html(items, cache, args.out))


if __name__ == "__main__":
    main()
