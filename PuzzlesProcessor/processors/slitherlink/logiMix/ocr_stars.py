"""
Difficulty stars of Slitherlink (logiMix).

The stars are printed in the top-left corner, outside the frame: on its left
(10x15, 11x11) or above it (23x17). Hand-written notes elsewhere in the background
(digits on the right of the frame, numbers under it) have star-like sizes, so a star
is searched only in the top-left part of the background (v4).
"""
from processors.common.logiMix.ocr_difficulty import filter_star_components

# A star's centre must lie left of x_min + STAR_AREA_X · frame width
# and above y_min + STAR_AREA_Y · frame height.
STAR_AREA_X = 0.3
STAR_AREA_Y = 0.3


def star_area(frame, part_x=STAR_AREA_X, part_y=STAR_AREA_Y):
    """(x_max, y_max) of the top-left search area; frame = find_white_frame() dict."""
    w = frame["x_max"] - frame["x_min"]
    h = frame["y_max"] - frame["y_min"]
    return frame["x_min"] + part_x * w, frame["y_min"] + part_y * h


def find_stars(components, filename_components, frame):
    """
    Difficulty stars: background components of a star size (filter_star_components)
    whose centre lies in the top-left area (star_area).
    Returns (stars, rejected): rejected = star-sized components outside the area
    (hand-written notes), for the debug image.
    """
    x_lim, y_lim = star_area(frame)
    stars, rejected = [], []
    for comp in filter_star_components(components, filename_components):
        cx, cy = comp["center"]
        (stars if cx <= x_lim and cy <= y_lim else rejected).append(comp)
    stars.sort(key=lambda s: (s["bbox"][0], s["bbox"][1]))
    return stars, rejected
