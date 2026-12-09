"""
Difficulty stars of Architect (logiMix): stars are searched only OUTSIDE the box
around the puzzle content (grid + clue numbers + ID), so a clue digit or a house
can never be counted as a star (v4); pieces of a broken star are merged into
one star before the size filter (v5, as in nonogram ocr_misc).
"""

# A clue number is at most this far (px) from the grid; components further away
# (e.g. a piece of a star that passed the digit size filter) do not extend the box.
CLUE_MAX_GAP = 100


def union_box(boxes):
    """(x0, y0, x1, y1) around all (x, y, w, h) boxes; None for no boxes."""
    boxes = list(boxes)
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes))


def content_box(grid_bbox, top_digits, left_digits, filename_components, max_gap=CLUE_MAX_GAP):
    """
        Box (x0, y0, x1, y1) around the puzzle content, in rotated image coordinates:
          - the grid (largest component),
          - the column clues above it and the row clues left of it, only those
            at most max_gap px from the grid,
          - the filename (ID) characters.
    """
    gx, gy, gw, gh = grid_bbox
    boxes = [tuple(grid_bbox)]
    for d in top_digits:
        x, y, w, h = d["bbox"]
        if gy - (y + h) <= max_gap:
            boxes.append((x, y, w, h))
    for d in left_digits:
        x, y, w, h = d["bbox"]
        if gx - (x + w) <= max_gap:
            boxes.append((x, y, w, h))
    boxes += [tuple(c["bbox"]) for c in filename_components]
    return union_box(boxes)


def split_stars_by_box(stars, box):
    """
        (kept, rejected): a star is rejected when the centre of its bbox lies inside box.
    """
    if box is None:
        return list(stars), []
    x0, y0, x1, y1 = box
    kept, rejected = [], []
    for s in stars:
        x, y, w, h = s["bbox"]
        cx, cy = x + w / 2, y + h / 2
        (rejected if x0 <= cx <= x1 and y0 <= cy <= y1 else kept).append(s)
    return kept, rejected


# ---------------------------------------------------------------------------
# Stars broken into pieces (v5): merge the pieces, then filter by size
# ---------------------------------------------------------------------------

# Pieces shorter than this on both sides are specks (dropped).
NOISE_MIN = 10
# A star: longer side in [STAR_MIN, STAR_MAX] px, shorter / longer side >= STAR_MIN_ASPECT.
# STAR_MAX also stops merging: two whole stars side by side give a box > STAR_MAX.
STAR_MIN = 100
STAR_MAX = 210
STAR_MIN_ASPECT = 0.7
# Pieces whose boxes are closer than MERGE_GAP px (in both directions) are merged.
MERGE_GAP = 10


def boxes_touch(a, b, gap):
    """Boxes (x, y, w, h) overlap or are at most gap px apart in both directions."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax <= bx + bw + gap and bx <= ax + aw + gap and ay <= by + bh + gap and by <= ay + ah + gap


def union_xywh(a, b):
    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
    return x0, y0, x1 - x0, y1 - y0


def merge_pieces(pieces, max_size=STAR_MAX, gap=MERGE_GAP):
    """
        Merges touching / close pieces as long as the merged box fits a star
        (longer side <= max_size). The pair with the smallest merged box is merged
        first, so a piece joins its own star rather than a neighbouring one.
        pieces / result: dicts with "bbox" and "parts" (the original components).
    """
    groups = [{"bbox": tuple(p["bbox"]), "parts": [p]} for p in pieces]
    while True:
        best = None
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                a, b = groups[i]["bbox"], groups[j]["bbox"]
                if not boxes_touch(a, b, gap):
                    continue
                u = union_xywh(a, b)
                if max(u[2], u[3]) > max_size:
                    continue
                if best is None or u[2] * u[3] < best[0]:
                    best = (u[2] * u[3], i, j, u)
        if best is None:
            return groups
        _, i, j, u = best
        groups[i] = {"bbox": u, "parts": groups[i]["parts"] + groups[j]["parts"]}
        del groups[j]


def is_star(bbox, star_min=STAR_MIN, star_max=STAR_MAX, min_aspect=STAR_MIN_ASPECT):
    _, _, w, h = bbox
    long_side, short_side = max(w, h), min(w, h)
    return star_min <= long_side <= star_max and short_side >= min_aspect * long_side


def find_stars(components, filename_components, content):
    """
        Difficulty stars:
          1. components outside the content box (centre outside), not filename characters,
             not specks (both sides < NOISE_MIN), not larger than a star,
          2. touching / close pieces merged (merge_pieces),
          3. merged boxes of a star size and shape are the stars.
        Returns (stars, rejected): stars as dicts with "bbox" and "parts";
        rejected = star-sized components inside the content box (for the review).
    """
    filename_centers = {tuple(c["center"]) for c in filename_components}
    outside, rejected = [], []
    for comp in components:
        if tuple(comp["center"]) in filename_centers:
            continue
        x, y, w, h = comp["bbox"]
        if max(w, h) < NOISE_MIN or max(w, h) > STAR_MAX:
            continue
        kept, inside = split_stars_by_box([comp], content)
        if inside:
            if is_star(comp["bbox"]):
                rejected.append(comp)
            continue
        outside.append(comp)
    stars = [g for g in merge_pieces(outside) if is_star(g["bbox"])]
    stars.sort(key=lambda s: (s["bbox"][0], s["bbox"][1]))
    return stars, rejected
