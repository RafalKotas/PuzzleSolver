"""
Difficulty stars of Piramids (logiMix).

  1. Stars are searched only in the star area: from the top left corner of the image to the
     top left corner of the grid (star_area). Clue digits, the filename and the grid lie
     outside it, so they can never be counted as stars.
  2. A star broken into pieces by the scan (e.g. 2023/11/17_1: three strokes, each too small
     for a star) is merged back into one star before the size filter (merge_pieces, as in
     architect ocr_stars v5 / nonogram ocr_misc).
"""
import numpy as np

# Pieces shorter than this on both sides are specks (dropped).
NOISE_MIN = 10
# A star: longer side in [STAR_MIN, STAR_MAX] px, shorter / longer side >= STAR_MIN_ASPECT.
# STAR_MAX also stops merging: two stars side by side give a box > STAR_MAX.
# Generous, because only the star area is searched (whole stars ~146 x 129 px).
STAR_MIN = 80
STAR_MAX = 200
STAR_MIN_ASPECT = 0.6
# Pieces whose boxes are closer than MERGE_GAP px (in both directions) are merged.
# Two stars are only ~10 px apart, so the gap must be smaller; the pieces of one star
# overlap once the boxes of its first pieces are joined (the union box covers the rest).
MERGE_GAP = 5


def star_area(white_frame_rot):
    """(x0, y0, x1, y1): from the top left corner of the image to the top left corner of the grid."""
    return 0, 0, int(white_frame_rot["x_min"]), int(white_frame_rot["y_min"])


def in_area(bbox, area):
    """The centre of the box (x, y, w, h) lies inside area (x0, y0, x1, y1)."""
    x, y, w, h = bbox
    cx, cy = x + w / 2, y + h / 2
    x0, y0, x1, y1 = area
    return x0 <= cx < x1 and y0 <= cy < y1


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
    (longer side <= max_size). The pair with the smallest merged box is merged first,
    so a piece joins its own star rather than the neighbouring one.
    pieces: components with "bbox"; result: dicts with "bbox" and "parts".
    """
    groups = [{"bbox": tuple(int(v) for v in p["bbox"]), "parts": [p]} for p in pieces]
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


def as_star(group):
    """A merged group as a component: bbox, centre, mask (all parts) and the parts."""
    x, y, w, h = group["bbox"]
    masks = [p["mask"] for p in group["parts"] if p.get("mask") is not None]
    mask = np.any(masks, axis=0).astype(np.uint8) if masks else None
    return {"bbox": (x, y, w, h), "center": (int(x + w / 2), int(y + h / 2)),
            "mask": mask, "area": sum(int(p.get("area", 0)) for p in group["parts"]),
            "parts": group["parts"]}


def find_stars(components, filename_components, white_frame_rot):
    """
    Difficulty stars:
      1. background components with the centre in the star area (star_area), not filename
         characters, not specks (longer side < NOISE_MIN), not larger than a star,
      2. touching / close pieces merged (merge_pieces),
      3. merged boxes of a star size and shape are the stars.
    Returns the stars (sorted left -> right); difficulty = their number.
    """
    area = star_area(white_frame_rot)
    filename_centers = {tuple(c["center"]) for c in filename_components}
    pieces = []
    for comp in components:
        if tuple(comp["center"]) in filename_centers:
            continue
        x, y, w, h = comp["bbox"]
        if max(w, h) < NOISE_MIN or max(w, h) > STAR_MAX:
            continue
        if in_area(comp["bbox"], area):
            pieces.append(comp)
    stars = [as_star(g) for g in merge_pieces(pieces) if is_star(g["bbox"])]
    stars.sort(key=lambda s: (s["bbox"][0], s["bbox"][1]))
    return stars
