"""
Difficulty stars of Architect (logiMix): stars are searched only OUTSIDE the box
around the puzzle content (grid + clue numbers + ID), so a clue digit or a house
can never be counted as a star.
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
