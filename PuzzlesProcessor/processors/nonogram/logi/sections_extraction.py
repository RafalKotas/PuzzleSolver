"""
Cutting the areas out of the straightened, binarized image.

Points (x, y) come from grid_detection:
    🟢 start_point     – top-left corner of the stars area
    🔴 left_then_high  – top-left corner of the row clues
    🔵 high_then_left  – top-left corner of the column clues
    lowest_point       – bottom edge of the board (the ID area uses the whole grid instead)
    rightmost_point    – right edge of the board

        🟢 . . . . 🔵━━━━━━━━━━━┓
        .  stars    ┃ columns   ┃
        🔴━━━━━━━━━━╋━━━━━━━━━━━┫
        ┃ rows      ┃  board    ┃
        ┗━━━━━━━━━━━┻━━━━━━━━━━━┛  <- lowest_point
                     id
                                ^ rightmost_point

The stars area reaches STARS_MARGIN_LEFT px further left than 🟢 and up to the top of
the image (STARS_MARGIN_TOP = None) – stars can stick out left of the grid or lie above it:

    ┌ − − − − − − − − − ┐   <- y = 0
    ╎      stars        ╎
    ╎       🟢 . . . . 🔵━━━━━━━━━━━┓
    ╎       .           ┃ columns   ┃
    └ − − − 🔴━━━━━━━━━━╋━━━━━━━━━━━┫
     <-200->

Each area has two functions:
    *_box(...)     – the rectangle (x_min, y_min, x_max, y_max), x_max/y_max exclusive,
    extract_*(...) – the crop of the image for that rectangle.
Rectangles are also used by the preview (drawing the areas on the image).
Crops are numpy views, not copies.
"""

import cv2
import numpy as np

from processors.common.components import find_components


def crop(img, box):
    """Crops img to box = (x_min, y_min, x_max, y_max)."""
    x_min, y_min, x_max, y_max = box
    return img[y_min:y_max, x_min:x_max]


# --------------------------------------------------------------------------- #
# Rectangles
# --------------------------------------------------------------------------- #

# How far the stars area reaches LEFT of the grid (🟢.x). Stars are sometimes printed
# partly or fully left of the row clues' left edge; without the margin they are cut
# at 🟢.x and not counted (e.g. logi 2024/04/31, logiMix 2024/07/57, logiMix 2025/11/42).
STARS_MARGIN_LEFT = 200

# How far the stars area reaches UP from 🟢.y; None = up to the top of the image.
# Stars are sometimes printed above the grid, in the white strip above the column clues
# (e.g. logi 2025/10/30, logiMix 2022/06/57).
STARS_MARGIN_TOP = None


def stars_box(start_point, left_then_high, high_then_left,
              margin_left=STARS_MARGIN_LEFT, margin_top=STARS_MARGIN_TOP):
    """
        Top-left area between 🟢 and 🔵/🔴 – contains the difficulty stars.
            x: 🟢.x − margin_left … 🔵.x
            y: 🟢.y − margin_top (None = top of the image) … 🔴.y
        Both start values are clamped at 0.
    """
    x_min, x_max = sorted([start_point[0], high_then_left[0]])
    y_min, y_max = sorted([start_point[1], left_then_high[1]])
    y_min = 0 if margin_top is None else y_min - margin_top
    return max(0, x_min - margin_left), max(0, y_min), x_max, y_max


def rows_box(left_then_high, high_then_left, lowest_point):
    """
        Row clues (left of the board).
            x: 0 (fully to the left for safety) … max(red.x, blue.x)
            y: red.y … lowest grid point
    """
    x_max = max(left_then_high[0], high_then_left[0])
    return 0, left_then_high[1], x_max, lowest_point[1]


def columns_box(left_then_high, high_then_left, rightmost_point):
    """
        Column clues (above the board).
            x: blue.x … rightmost grid point
            y: 0 (top of the image) … red.y
    """
    x_min, x_max = sorted([high_then_left[0], rightmost_point[0]])
    y_min, y_max = sorted([0, left_then_high[1]])
    return x_min, y_min, x_max, y_max


def id_box(bin_full, grid_comp, min_width=12, min_height=30, max_gap=3):
    """
        Area below the board with the puzzle ID (e.g. 'o11539').

        The ID can be printed only 2–3 px below the bottom grid line, and that line
        is not perfectly straight (it can dip a few pixels elsewhere). So the search
        area is defined per column of pixels: only white pixels BELOW the grid in
        their own column, and not belonging to the grid, are considered.

        1. Seeds: components that look like characters (at least min_width × min_height)
           – dust and short page lines are ignored.
        2. Growth: every white pixel connected to a seed across a gap of at most
           max_gap pixels is added (pieces of characters broken by the print).
        3. The box is spanned by the topmost, lowest, leftmost and rightmost
           white pixel of the grown area.

        Returns None if no seed was found.
    """
    h, w = bin_full.shape

    # Bottom edge of the grid in every column (grid_comp is a list of (y, x))
    ys = np.fromiter((p[0] for p in grid_comp), dtype=np.int64, count=len(grid_comp))
    xs = np.fromiter((p[1] for p in grid_comp), dtype=np.int64, count=len(grid_comp))
    bottom = np.full(w, -1, dtype=np.int64)
    np.maximum.at(bottom, xs, ys)
    has_grid = bottom >= 0

    # Search from just below the (nearly) highest part of the bottom edge;
    # a few columns where the grid ends higher (line ends, gaps) are ignored.
    y_start = int(np.percentile(bottom[has_grid], 5)) + 1
    if y_start >= h:
        return None
    bottom[~has_grid] = y_start - 1

    region = bin_full[y_start:h, :].copy()
    row_y = np.arange(y_start, h)[:, None]
    region[row_y <= bottom[None, :]] = 0                  # at or above the grid in this column
    grid_rows = ys >= y_start
    region[ys[grid_rows] - y_start, xs[grid_rows]] = 0    # pixels of the grid itself

    # 1. Seeds
    components, labels = find_components(region)
    seeds = [c for c in components if c.w >= min_width and c.h >= min_height]
    if not seeds:
        return None

    # 2. Growth: a dilation closes gaps up to max_gap px, so pieces of a broken
    #    character end up in the same grown component as the character's seed
    size = 2 * max_gap + 1
    grown = cv2.dilate(region, np.ones((size, size), np.uint8))
    _, grown_labels = cv2.connectedComponents(grown, connectivity=8)
    seed_mask = np.isin(labels, [c.label for c in seeds])
    keep = np.unique(grown_labels[seed_mask])
    text_mask = np.isin(grown_labels, keep) & (region == 255)   # original pixels only

    # 3. Box from the extreme white pixels
    ty, tx = np.nonzero(text_mask)
    return (
        int(tx.min()),
        y_start + int(ty.min()),
        int(tx.max()) + 1,
        y_start + int(ty.max()) + 1,
    )


# --------------------------------------------------------------------------- #
# Crops
# --------------------------------------------------------------------------- #

def extract_stars_area(bin_full, start_point, left_then_high, high_then_left):
    return crop(bin_full, stars_box(start_point, left_then_high, high_then_left))


def extract_rows_area(bin_full, left_then_high, high_then_left, lowest_point):
    return crop(bin_full, rows_box(left_then_high, high_then_left, lowest_point))


def extract_columns_area(bin_full, left_then_high, high_then_left, rightmost_point):
    return crop(bin_full, columns_box(left_then_high, high_then_left, rightmost_point))


def extract_id_area(bin_full, grid_comp):
    box = id_box(bin_full, grid_comp)
    return None if box is None else crop(bin_full, box)