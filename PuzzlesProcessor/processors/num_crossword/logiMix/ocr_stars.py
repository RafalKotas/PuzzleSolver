"""
Difficulty stars of a number crossword (logiMix): above the board, at its left side.

The title ("Sprawdz mozliwe cyfry - str. 67") lies above the board too, right of the stars.
Its letters are at most ~82 px high, a star is ~147 x 129 px; merged letters of one line grow
only in width, so a star must be at least STAR_MIN px in both directions.
Pieces of a star broken by the scan are merged first (merge_pieces, as in piramids).
"""
import numpy as np

NOISE_MIN = 10            # pieces shorter than this on both sides are specks
STAR_MIN = 100            # a star: both sides in [STAR_MIN, STAR_MAX] px
STAR_MAX = 200            # (also stops merging: two stars side by side are wider)
MERGE_GAP = 5             # px between the boxes of two pieces of one star (stars are ~10 px apart)
STAR_AREA_WIDTH = 0.5     # the star area: above the board, left of this part of the board width


def star_area(board):
    """(x0, y0, x1, y1): above the board, from the left edge of the image to the middle of the board."""
    x1 = board["x_min"] + STAR_AREA_WIDTH * (board["x_max"] - board["x_min"])
    return 0, 0, int(x1), int(board["y_min"])


def in_area(bbox, area):
    x, y, w, h = bbox
    cx, cy = x + w / 2, y + h / 2
    x0, y0, x1, y1 = area
    return x0 <= cx < x1 and y0 <= cy < y1


def boxes_touch(a, b, gap):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax <= bx + bw + gap and bx <= ax + aw + gap and ay <= by + bh + gap and by <= ay + ah + gap


def union_xywh(a, b):
    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
    return x0, y0, x1 - x0, y1 - y0


def merge_pieces(pieces, max_size=STAR_MAX, gap=MERGE_GAP):
    """
    Merges touching / close pieces as long as the merged box fits a star (both sides
    <= max_size); the pair with the smallest merged box first.
    Returns dicts with "bbox" and "parts".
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


def is_star(bbox):
    _, _, w, h = bbox
    return STAR_MIN <= w <= STAR_MAX and STAR_MIN <= h <= STAR_MAX


def find_stars(components, board):
    """
    components: ink components of the rotated image (dicts with "bbox").
    Returns (stars, pieces, area): stars = merged groups of a star size in the star area
    (sorted left -> right), pieces = all candidate pieces (for the debug image).
    """
    area = star_area(board)
    pieces = [c for c in components
              if in_area(c["bbox"], area)
              and NOISE_MIN <= max(c["bbox"][2], c["bbox"][3]) <= STAR_MAX]
    stars = [g for g in merge_pieces(pieces) if is_star(g["bbox"])]
    stars.sort(key=lambda s: s["bbox"][0])
    return stars, pieces, area
