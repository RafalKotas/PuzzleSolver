"""
Recognition of the digit 2 by its diagonal stroke (between the upper arc and the bottom bar).

The old rule in classify_digit_by_stats ("3 of the bottom 7 rows are ink across >= 80 % of the
width") also fires for a bold 3 / 5 / 6, whose rounded bottom is that wide a few px above the
bottom (piramids 2026/02/50_1: p06133 read as p06123). The upper arc of a 2 and a 3 is almost
the same; what only a 2 has is the diagonal rising from the bottom bar to the right.
"""
import numpy as np

# has_two_diagonal: the diagonal stroke of a 2 (between the upper arc and the bottom bar),
# followed row by row from the bottom up as a chain of short horizontal ink runs.
TWO_RUN_MIN = 0.12         # a run of the diagonal: 12-50 % of the digit width (its steep
TWO_RUN_MAX = 0.50         # lower end is only as wide as the stroke: ~0.17 of the width)
TWO_CHAIN_MIN = 0.40       # the chain must be at least 40 % of the digit height ...
TWO_CHAIN_MAX = 0.60       # ... and is not followed further than 60 %
TWO_MAX_FLAT = 0.20        # at most this part of the height in a row with the same start x
                           # (the lower end of the diagonal rises steeply from the bar)
TWO_MAX_BACK = 1           # px a run may start left of the run below it (scan noise)
TWO_BAR_MIN = 0.60         # the bottom bar: a run of at least 60 % of the width ...
TWO_BAR_GAP = 0.15         # ... at most this part of the height below the start of the chain
TWO_BAR_BOTTOM = 0.20      # ... in the bottom 20 % of the digit (the crossbar of a 4 is higher)


def row_runs(row):
    """Ink runs (x0, x1) of one row (ink = 255), x1 exclusive."""
    ink = np.concatenate(([0], (row == 255).astype(np.int8), [0]))
    d = np.diff(ink)
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def follow_chain(runs_by_row, y, run, w, h):
    """Follows the chain of short runs upward from run in row y. Returns the list of (y, x0, x1)."""
    chain = [(y, run[0], run[1])]
    flat = 1
    max_len = int(TWO_CHAIN_MAX * h)
    max_flat = max(2, int(round(TWO_MAX_FLAT * h)))
    while len(chain) < max_len and y > 0:
        y -= 1
        _, px0, px1 = chain[-1]
        nxt = [r for r in runs_by_row[y]
               if TWO_RUN_MIN * w <= r[1] - r[0] <= TWO_RUN_MAX * w
               and r[0] <= px1 and r[1] >= px0                # touches the run below
               and r[0] >= px0 - TWO_MAX_BACK]                 # starts at the same x or right of it
        if not nxt:
            break
        r = min(nxt, key=lambda r: r[0])
        flat = flat + 1 if r[0] <= px0 else 1
        if flat > max_flat:                                    # a vertical stroke, not a diagonal
            break
        chain.append((y, r[0], r[1]))
    return chain


def bar_below(runs_by_row, y, w, h):
    """A long run (the bottom bar of a 2) in one of the rows just below row y, in the bottom
    TWO_BAR_BOTTOM of the digit."""
    for yy in range(max(y + 1, int(h * (1 - TWO_BAR_BOTTOM))), min(h, y + 1 + max(1, int(round(TWO_BAR_GAP * h))))):
        if any(r[1] - r[0] >= TWO_BAR_MIN * w for r in runs_by_row[yy]):
            return True
    return False


def has_two_diagonal(img):
    """
    True if the digit (binary crop, ink = 255) has the diagonal stroke of a 2:
    from the bottom up, a connected chain of short runs (20-45 % of the width each),
    each starting at the same x or right of the run below it (at most TWO_MAX_FLAT of the
    height in a row at the same x), at least TWO_CHAIN_MIN of the height long; the bottom run
    lies whole in the left half (x0 and x1: a 0 whose bottom arc is split by a 1-px gap
    starts a chain at x 12..21 of 27 - x0 left of the middle, but the run on its right side), right above the bottom bar (bar_below), the top run in the
    right half. The bar keeps a 7 (its diagonal has no bar below) and a 4 (its crossbar lies
    higher, ~70 % of the height) from being a 2.
    """
    h, w = img.shape
    if h < 10 or w < 5:
        return False
    runs_by_row = [row_runs(img[y]) for y in range(h)]
    for y in range(h - 1, int(h * (1 - TWO_CHAIN_MAX)) - 1, -1):     # start in the lower part
        for run in runs_by_row[y]:
            if not TWO_RUN_MIN * w <= run[1] - run[0] <= TWO_RUN_MAX * w:
                continue
            if not run[1] <= w / 2:                                    # bottom run: whole in the left half
                continue
            if not bar_below(runs_by_row, y, w, h):                    # right above the bottom bar
                continue
            chain = follow_chain(runs_by_row, y, run, w, h)
            if len(chain) >= TWO_CHAIN_MIN * h and w / 2 <= chain[-1][1] < w:   # top run: right half
                return True
    return False
