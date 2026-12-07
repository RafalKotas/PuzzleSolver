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

The stars area is bigger than the 🟢/🔵/🔴 corner – stars can stick out left of the grid
or lie above it (see stars_box and extract_stars_area).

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

# The stars area is bigger than the corner between 🟢, 🔵 and 🔴, because stars are
# sometimes printed outside it:
#   - partly or fully left of the grid (e.g. logi 2024/04/31, logiMix 2024/07/57),
#   - above the grid, also above the first column clues (e.g. logi 2025/10/30,
#     logiMix 2022/06/57).
STARS_MARGIN_LEFT = 200     # px left of 🟢
STARS_MARGIN_RIGHT = 300    # px right of 🔵 – the strip ABOVE the column clues
STARS_MARGIN_TOP = None     # px above 🟢; None = up to the top of the image


def stars_box(start_point, left_then_high, high_then_left,
              margin_left=STARS_MARGIN_LEFT, margin_right=STARS_MARGIN_RIGHT,
              margin_top=STARS_MARGIN_TOP):
    """
        Bounding rectangle of the stars area:
            x: 🟢.x − margin_left … 🔵.x + margin_right
            y: 🟢.y − margin_top (None = top of the image) … 🔴.y
        Start values are clamped at 0 (too large end values are fine for slicing).

        The part right of 🔵.x and below 🔵.y holds the column clues, not stars –
        see stars_masked_box; extract_stars_area blanks it.
    """
    x_min, x_max = sorted([start_point[0], high_then_left[0]])
    y_min, y_max = sorted([start_point[1], left_then_high[1]])
    y_min = 0 if margin_top is None else y_min - margin_top
    return max(0, x_min - margin_left), max(0, y_min), x_max + margin_right, y_max


def stars_masked_box(start_point, left_then_high, high_then_left, **margins):
    """
        Part of stars_box covering the column clues (right of 🔵.x, below 🔵.y) –
        blanked in the stars area, so clue digits and grid lines are not seen there.
    """
    _, _, x_max, y_max = stars_box(start_point, left_then_high, high_then_left, **margins)
    return high_then_left[0], high_then_left[1], x_max, y_max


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


# Characters of the ID stand close to each other: the centres of neighbouring characters
# are about 30–40 px apart. Anything farther than ID_MAX_CHAR_DISTANCE px from every
# character of the ID (page edges, scratches, curves, black bars at the bottom of the
# scan) is not part of it.
ID_MAX_CHAR_DISTANCE = 120


def id_box(bin_full, grid_comp, min_width=12, min_height=20, max_gap=3,
           max_char_distance=ID_MAX_CHAR_DISTANCE):
    """
        Area below the board with the puzzle ID (e.g. 'o11539').

        The ID can be printed only 2–3 px below the bottom grid line, and that line
        is not perfectly straight (it can dip a few pixels elsewhere). So the search
        area is defined per column of pixels: only white pixels BELOW the grid in
        their own column, and not belonging to the grid, are considered.

        1. Seeds: components that look like characters (at least min_width × min_height)
           – dust and short page lines are ignored. min_height 20: the "o" is only
           29–33 px high (digits 40–43), with 30 it was sometimes lost (logi o10304).
        2. Growth: every white pixel connected to a seed across a gap of at most
           max_gap pixels is added (pieces of characters broken by the print).
        3. Cluster: the centres of the grown pieces (centre of their bounding box)
           are grouped – a piece joins a group if its centre is at most
           max_char_distance px from the centre of any piece of the group.
           The group with the most seeds is the ID; the rest is junk.
        4. The box is spanned by the topmost, lowest, leftmost and rightmost
           white pixel of that group.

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

    # 3. Keep only the cluster of pieces that forms the ID
    keep = id_cluster(text_mask, grown_labels, keep, labels, seeds, max_char_distance)
    text_mask &= np.isin(grown_labels, keep)

    # 4. Box from the extreme white pixels
    ty, tx = np.nonzero(text_mask)
    return (
        int(tx.min()),
        y_start + int(ty.min()),
        int(tx.max()) + 1,
        y_start + int(ty.max()) + 1,
    )


def id_cluster(text_mask, grown_labels, pieces, seed_labels, seeds, max_distance):
    """
        Groups the grown pieces by the distance of their centres (single linkage:
        a chain of pieces, each at most max_distance from the next one, is one group)
        and returns the labels of the group with the most seeds (ties: more ink).
    """
    pieces = [int(p) for p in pieces if p != 0]
    if len(pieces) <= 1:
        return pieces

    centres, ink = [], []
    for p in pieces:
        ys, xs = np.nonzero(text_mask & (grown_labels == p))
        if len(xs) == 0:
            centres.append((np.inf, np.inf))
            ink.append(0)
            continue
        centres.append(((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2))
        ink.append(len(xs))
    centres = np.array(centres, dtype=float)

    # Single-linkage groups (union–find)
    parent = list(range(len(pieces)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(pieces)):
        for j in range(i + 1, len(pieces)):
            if np.hypot(*(centres[i] - centres[j])) <= max_distance:
                parent[root(i)] = root(j)

    # Seeds per piece: the grown piece that contains the seed's pixels
    seeds_in = {p: 0 for p in pieces}
    for c in seeds:
        ys, xs = np.nonzero(seed_labels == c.label)
        p = int(grown_labels[ys[0], xs[0]])
        if p in seeds_in:
            seeds_in[p] += 1

    groups = {}
    for i, p in enumerate(pieces):
        groups.setdefault(root(i), []).append(i)
    best = max(groups.values(),
               key=lambda g: (sum(seeds_in[pieces[i]] for i in g), sum(ink[i] for i in g)))
    return [pieces[i] for i in best]


# --------------------------------------------------------------------------- #
# Crops
# --------------------------------------------------------------------------- #

def extract_stars_area(bin_full, start_point, left_then_high, high_then_left):
    """
        Stars area = stars_box with the column clues part (stars_masked_box) blanked:

            ┌ − − − − − − − − − − − − − − − ┐   <- y = 0
            ╎              ╎                ╎
            ╎       🟢 . . 🔵━━━━━━━━━━━━━━━━━━━━┓
            ╎       .      ┃ blanked        ┃ columns
            └ − − − 🔴━━━━━╋━━━━━━━━━━━━━━━━━━━━┫
             <-200->        <-----300------>

        A copy (not a view), so blanking does not change bin_full.
    """
    box = stars_box(start_point, left_then_high, high_then_left)
    area = crop(bin_full, box).copy()
    mx0, my0, _, _ = stars_masked_box(start_point, left_then_high, high_then_left)
    area[max(0, my0 - box[1]):, max(0, mx0 - box[0]):] = 0
    return area


def extract_rows_area(bin_full, left_then_high, high_then_left, lowest_point):
    return crop(bin_full, rows_box(left_then_high, high_then_left, lowest_point))


def extract_columns_area(bin_full, left_then_high, high_then_left, rightmost_point):
    return crop(bin_full, columns_box(left_then_high, high_then_left, rightmost_point))


# The ID box found by id_box can miss the top (or bottom) of the characters: pixels at
# or above the grid's bottom edge in their column are not searched, so a character
# printed close to the grid loses its top. The characters are grown back by up to
# ID_GROW px up and down (see grow_id_area).
ID_GROW = 15


def extract_id_area(bin_full, grid_comp, grow=ID_GROW):
    box = id_box(bin_full, grid_comp)
    if box is None:
        return None
    return grow_id_area(bin_full, box, grow) if grow else crop(bin_full, box)


def grow_id_area(bin_full, box, grow=ID_GROW, line_ratio=2.0, return_added=False):
    """
        ID area = the id_box extended by `grow` px up and down, keeping only ink that is
        connected to the characters found in the original box:

            ┌───────────────┐  <- y_min − grow
            │  (grid line)  │     rows of the grid line are removed first
            ├───────────────┤  <- id_box y_min
            │  o 1 0 9 2 5  │     original box – the characters (seeds)
            ├───────────────┤  <- id_box y_max
            │               │
            └───────────────┘  <- y_max + grow

        1. Rows of the upper extension with a horizontal ink run longer than
           line_ratio × character height (or 80% of the area width) are the grid's
           bottom line – removed
           (with one row around them, the ragged edge of the line).
        2. Connected components of what is left; only components that reach into the
           original box are kept – the missing tops / bottoms of the characters.
           Anything else (page dust, rests of lines) is removed.
        The x range stays the same as in id_box.
        Returns a new array (bin_full is not changed); with return_added=True also
        a boolean mask of the pixels added by the growth (for the filename gallery).
    """
    h = bin_full.shape[0]
    x0, y0, x1, y1 = box
    top, bottom = max(0, y0 - grow), min(h, y1 + grow)
    area = bin_full[top:bottom, x0:x1].copy()
    core_from, core_to = y0 - top, y1 - top                 # original box rows in `area`

    # 1. Grid line rows in the upper extension
    min_run = min(line_ratio * (y1 - y0), 0.8 * (x1 - x0))
    line_rows = [r for r in range(core_from) if longest_run(area[r]) >= min_run]
    for r in line_rows:
        area[max(0, r - 1):min(core_from, r + 2)] = 0

    # 2. Keep only what is connected to the original characters
    _, labels = cv2.connectedComponents(area, connectivity=8)
    keep = np.unique(labels[core_from:core_to][area[core_from:core_to] > 0])
    area[~np.isin(labels, keep)] = 0
    if not return_added:
        return area
    original = np.zeros(area.shape, dtype=bool)
    original[core_from:core_to] = bin_full[y0:y1, x0:x1] > 0
    return area, (area > 0) & ~original


def longest_run(row):
    """Length of the longest continuous run of ink (255) in a 1-D array."""
    padded = np.concatenate(([0], (row > 0).astype(np.int8), [0]))
    edges = np.flatnonzero(np.diff(padded))
    return int((edges[1::2] - edges[::2]).max()) if len(edges) else 0
