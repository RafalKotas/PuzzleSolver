"""
Characteristic points of the nonogram grid + debug drawing.

After binarization the grid (together with the lines of both clue areas)
is one connected component shaped like an upside-down L:

        🟢 . . . . 🔵━━━━━━━━━━━┓
        .  stars    ┃ column    ┃
        .           ┃ clues     ┃
        🔴━━━━━━━━━━╋━━━━━━━━━━━┫
        ┃ row       ┃  board    ┃
        ┃ clues     ┃           ┃
        ┗━━━━━━━━━━━┻━━━━━━━━━━━┛
                     ID (e.g. o11539)

The stars area has no lines of its own – it is the empty corner left over
by the L shape. Its corner 🟢 is computed from 🔴 and 🔵.

Point formats: grid_comp stores pixels as (y, x); all returned points are (x, y).
"""

import cv2


def find_grid_corner_points(grid_comp, tolerance=25):
    """
        grid_comp – pixels of the grid component as (y, x).
        Returns three points as (x, y):
        🟢 start_point     = (red.x, blue.y)                 – top-left corner of the stars area
        🔴 left_then_high  = leftmost (± tol), then topmost  – top-left corner of the row clues
        🔵 high_then_left  = topmost (± tol), then leftmost  – top-left corner of the column clues

        Why a tolerance band instead of the single extreme pixel:
        lines are a few pixels thick and a scan is never perfectly straight,
        so the ends of the lines are not exactly at the same X (or Y).
        The band collects all line ends near the extreme, then we pick the right one.
    """
    points = [(x, y) for (y, x) in grid_comp]

    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)

    # 🔵 Top band = upper ends of the column-clue lines; the leftmost of them
    #    is the left edge of the column clues.
    top_band = [p for p in points if min_y <= p[1] <= min_y + tolerance]
    high_then_left = min(top_band, key=lambda p: (p[0], p[1]))  # min X, tie → min Y

    # 🔴 Left band = left ends of the row-clue lines; the topmost of them
    #    is the top edge of the row clues.
    left_band = [p for p in points if min_x <= p[0] <= min_x + tolerance]
    left_then_high = min(left_band, key=lambda p: (p[1], p[0]))  # min Y, tie → min X

    # 🟢 Corner of the stars area: X of the row clues, Y of the column clues
    start_point = (left_then_high[0], high_then_left[1])

    return start_point, left_then_high, high_then_left


def find_lowest_point(grid_comp):
    """
        Lowest grid pixel (max Y) – the bottom edge of the board.
        The ID area starts just below it. grid_comp is (y, x), returns (x, y).
    """
    y, x = max(grid_comp, key=lambda p: p[0])
    return x, y


def find_rightmost_point(grid_comp):
    """
        Rightmost grid pixel (max X) – the right edge of the board.
        The column-clue area ends here. grid_comp is (y, x), returns (x, y).
    """
    y, x = max(grid_comp, key=lambda p: p[1])
    return x, y


# --------------------------------------------------------------------------- #
# Debug drawing – each function returns a new BGR image, saving is up to the caller
# --------------------------------------------------------------------------- #

def mark_component(bin_img, component):
    """Colors the component's (y, x) pixels yellow."""
    color = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)
    for (y, x) in component:
        color[y, x] = (0, 255, 255)
    return color


def draw_points(bin_img, colored_points, radius):
    """
        colored_points – list of ((x, y), (b, g, r)).
        Each point is drawn as a (2*radius+1) square, clipped to the image.
    """
    color = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)
    for (x, y), col in colored_points:
        color[max(0, y - radius):y + radius + 1, max(0, x - radius):x + radius + 1] = col
    return color


def draw_corner_points(bin_img, start_point, left_then_high, high_then_left):
    """Draws the three corner points (🟢 🔴 🔵) on the binarized image."""
    return draw_points(bin_img, [
        (start_point, (0, 255, 0)),      # 🟢 green
        (left_then_high, (0, 0, 255)),   # 🔴 red
        (high_then_left, (255, 0, 0)),   # 🔵 blue
    ], radius=4)