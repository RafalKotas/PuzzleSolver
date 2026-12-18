"""Debug images of the number crossword pipeline (written only with debug=True)."""
import cv2

GREEN = (0, 200, 0)
ORANGE = (0, 140, 255)
YELLOW = (0, 220, 255)
MAGENTA = (255, 0, 255)
GRAY = (160, 160, 160)
EDGE_COLOURS = {"top": (0, 0, 255), "bottom": (0, 255, 0), "left": (255, 0, 0), "right": (0, 255, 255)}


def to_bgr(img):
    return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if img.ndim == 2 else img.copy()


def rect(img, box, colour, thickness=3):
    x, y, w, h = (int(v) for v in box)
    cv2.rectangle(img, (x, y), (x + w, y + h), colour, thickness)


def label(img, text, x, y, colour, scale=1.0):
    cv2.putText(img, text, (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, scale, colour, 2)


def debug_board_edges(mask, details, angle, path):
    """
    The board mask (dimmed) with the points of each edge that lie on its fitted line
    (top red, bottom green, left blue, right yellow), the lines (white) and the angles.
    """
    img = to_bgr(mask) // 3
    h, w = mask.shape
    for side, colour in EDGE_COLOURS.items():
        if side not in details:
            continue
        slope, offset, pos, val = details[side]
        horizontal = side in ("top", "bottom")
        for p, v in zip(pos[::4], val[::4]):
            x, y = (p, v) if horizontal else (v, p)
            cv2.circle(img, (int(x), int(y)), 3, colour, -1)
        end = w - 1 if horizontal else h - 1
        a, b = (0, offset), (end, slope * end + offset)
        if not horizontal:
            a, b = (a[1], a[0]), (b[1], b[0])
        cv2.line(img, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), (255, 255, 255), 2)
    text = "board angle: " + ("none" if angle is None else f"{angle:.2f}") + "  edges: " + \
           ", ".join(f"{a:.2f}" for a in details.get("angles", []))
    label(img, text, 20, 50, (255, 255, 255), 1.4)
    cv2.imwrite(path, img)


def debug_board(image, board, area, path):
    """The rotated image with the board box (green) and the star area (orange)."""
    img = to_bgr(image)
    rect(img, (board["x_min"], board["y_min"], board["x_max"] - board["x_min"],
               board["y_max"] - board["y_min"]), GREEN, 6)
    x0, y0, x1, y1 = area
    rect(img, (x0, y0, x1 - x0, y1 - y0), ORANGE, 3)
    cv2.imwrite(path, img)


def debug_stars(image, pieces, stars, area, path):
    """Candidate pieces in the star area (gray), merged stars (yellow, with w x h)."""
    img = to_bgr(image)
    x0, y0, x1, y1 = area
    rect(img, (x0, y0, x1 - x0, y1 - y0), ORANGE, 2)
    for p in pieces:
        rect(img, p["bbox"], GRAY, 1)
    for s in stars:
        x, y, w, h = s["bbox"]
        rect(img, s["bbox"], YELLOW, 4)
        label(img, f"{w}x{h} ({len(s['parts'])})", x, y + h + 35, YELLOW)
    label(img, f"stars: {len(stars)}", max(20, x1 - 260), max(40, y1 - 15), YELLOW, 1.4)
    cv2.imwrite(path, img)


def debug_filename(image, digits, filename, path):
    """Filename characters (magenta) and the recognized filename."""
    img = to_bgr(image)
    for d in digits:
        rect(img, d["bbox"], MAGENTA, 2)
    if digits:
        x = min(d["bbox"][0] for d in digits)
        y = min(d["bbox"][1] for d in digits)
        label(img, filename or "(none)", x, y - 15, MAGENTA, 1.2)
    cv2.imwrite(path, img)


BLUE = (255, 120, 0)
RED = (0, 0, 255)


def debug_cells(board_bin, cells, path):
    """
    The board binary with the grid lines (green), the single white cells the grid was fitted to
    (thin red), white cells (blue "c,r") and clue cells (orange box, "c,r" and the number of
    light parts).
    """
    img = to_bgr(board_bin)
    h, w = board_bin.shape
    for x, y, bw, bh in cells["white_boxes"]:
        rect(img, (x, y, bw, bh), RED, 1)
    for x in cells["x_lines"]:
        cv2.line(img, (x, 0), (x, h - 1), GREEN, 3)
    for y in cells["y_lines"]:
        cv2.line(img, (0, y), (w - 1, y), GREEN, 3)
    for c in cells["cells"]:
        x0, y0, x1, y1 = c["box"]
        text = f"{c['col']},{c['row']}"
        if c["kind"] == "white":
            label(img, text, x0 + 15, y0 + 45, BLUE, 1.2)
        elif c["kind"] == "clue":
            rect(img, (x0 + 6, y0 + 6, x1 - x0 - 12, y1 - y0 - 12), ORANGE, 5)
            label(img, f"{text} ({c['parts']})", x1 - 150, y1 - 15, ORANGE, 1.0)  # bottom-right: no digits there
    label(img, f"grid {cells['cols']} x {cells['rows']}, pitch {cells['pitch'][0]:.1f} x {cells['pitch'][1]:.1f}",
          20, h - 20, GREEN, 1.4)
    cv2.imwrite(path, img)


CYAN = (255, 255, 0)


def debug_clue_digits(board_bin, clues, path):
    """
    The board binary with the clue quarters (across = yellow, down = cyan), the digit boxes
    (magenta), the digit count and the number read per quarter ("2:29") and the rejected components touching a quarter's
    border (thin gray).
    """
    img = to_bgr(board_bin)
    for c in clues:
        for key, colour in (("across", YELLOW), ("down", CYAN)):
            x0, y0, x1, y1 = c[key + "_quarter"]
            rect(img, (x0, y0, x1 - x0, y1 - y0), colour, 2)
            for d in c[key]:
                rect(img, d, MAGENTA, 3)
            if c[key]:
                value = c.get(key + "_value")
                text = str(len(c[key])) if value is None else f"{len(c[key])}:{value}"
                label(img, text, x0 + 6, y0 + 30, colour, 0.9)
        for r in c["rejected"]:
            rect(img, r, GRAY, 1)
    cv2.imwrite(path, img)
