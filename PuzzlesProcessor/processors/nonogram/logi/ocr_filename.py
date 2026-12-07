"""
OCR of the puzzle name from the area below the grid (e.g. 'o11539').

Steps:
  0. (see explain_characters) the 1st character is 'o'; digits with holes (0, 4, 6, 8, 9)
     are recognized by their holes, the rest by template matching:
  1. Characters – each character is a separate connected component;
     components are sorted left -> right.
  2. Normalization – all characters are scaled to a common size, so that
     characters of the same font are directly comparable.
  3. Matching – each character is resized to every template and compared
     pixel by pixel (MSE = mean squared error, lower = more similar).
     The template with the lowest MSE wins.

Templates: one PNG per character in TEMPLATES_DIR, the file name is the character
(e.g. 'o.png', '0.png', ..., '9.png'). Same colors as the input: white on black.
"""

import os
from functools import cache

import cv2
import numpy as np

from processors.common.components import find_components
from processors.common.ocr_board_common import compute_mse

TEMPLATES_DIR = "data/nonogram/templates/logi_nonograms/filename_chars"

# All characters of the ID stand on one baseline: their bottoms differ by a few px only.
# A box whose bottom is more than MAX_BOTTOM_DROP px below the typical (median) bottom is
# not a character – a bar, a scratch or a stroke reaching down next to the ID
# (e.g. logiMix 2024/08/28: a vertical bar ~65 px lower, logiMix 2025/10/21: a slash ~14 px lower).
MAX_BOTTOM_DROP = 10

# Digits recognized by their holes (enclosed background areas) before template matching.
# Measured on the templates (filename_chars):
#   0: 1 hole, 76% of the height    4: 1 hole, 36% high, a stem through the whole height,
#                                      nothing in the bottom-left corner
#   6: 1 hole, low (centre at 67%)  9: 1 hole, high (centre at 32%)    8: 2 holes
HOLE_MIN_AREA = 15            # smaller enclosed areas are print noise
ZERO_MIN_HOLE_HEIGHT = 0.55   # 1 hole at least this tall (of the character) -> 0
FOUR_MIN_LINE = 0.95          # 1 smaller hole + a straight ink line through ≥ 95% of the
                              # height (the stem) or of the width (the crossbar) -> 4 ...
FOUR_CORNER = (0.80, 0.45)    # ... and the bottom-left corner (below 80% of the height, left
FOUR_MAX_CORNER_INK = 0.10    # 45% of the width) is empty: 4 has 0% ink there, 6 / 9 / 0
                              # 27–93% (thick 6 and 9 also have 95% lines, but not this)
EIGHT_BAND = (0.35, 0.65)     # 2 holes: middle band; 1 ink piece = waist of 8, 2 pieces = 0
EIGHT_MAX_WAIST = 0.82        # ... and the 8 is pinched there: narrowest outer width / width
                              # (8: 0.62–0.72, 0 – also a 0 crossed by a line: 0.93–0.97)
DIGITS = "0123456789"
O_MAX_HEIGHT = 0.85           # the "o" is clearly lower than the digits: height below 85% of
                              # the median character height (o: 69–78%, digits: ~100%)
# How many characters a box holds – touching digits are merged into one box.
# Measured widths (px): 1 character 14–30 (1: 14–17, other digits 27–30),
# 2 touching characters 59–62, 3 touching characters 93–94. Ranges inclusive.
CHAR_COUNT_BY_WIDTH = [(14, 30, 1), (59, 62, 2), (93, 94, 3)]
TYPICAL_CHAR_WIDTH = 29       # for widths outside the ranges: round(width / 29)

ONE_MAX_WIDTH = 20            # a character without holes narrower than this (px) is 1
                              # (1: 16–17 px wide, other digits 28–30 px)
NO_HOLE_DIGITS = "2357"       # template candidates for a wider character without holes


def read_filename(id_img, images=None):
    """
        id_img – binary image of the ID area (white characters on black).
        images – optional DebugImages; saves fileNameChars/char_N.png.
        Returns e.g. 'o11539' ('' if no characters were found).
    """
    return "".join(char for _, char, _ in explain_characters(id_img, images))


def read_characters(id_img, images=None):
    """
        Steps 1–3 for every character.
        Returns a list of (box, character), box = [x_min, y_min, x_max, y_max]
        in id_img coordinates (inclusive), left → right.
    """
    return [(box, char) for box, char, _ in explain_characters(id_img, images) if box is not None]


def explain_characters(id_img, images=None):
    """
        Like read_characters, plus how each character was decided:
        returns a list of (box, character, method), method e.g. "o (1st)",
        "rule: 1 hole 76% high", "templates 12357".

        The 1st character is 'o' if it is clearly lower than the others; otherwise the 'o'
        was not found and is added in front (with box None). The others are digits:
          a) recognized by their holes when possible (classify_by_holes),
          b) a character without holes narrower than ONE_MAX_WIDTH px is 1,
        c) otherwise by template matching, only against digits – and against
             2, 3, 5, 7 only when the character has no hole.
    """
    # 1–2. Characters, scaled to a common size
    boxes = find_character_boxes(id_img)
    crops = [crop_box(id_img, b) for b in boxes]
    chars = normalize_characters(crops)

    if images is not None:
        for idx, char_img in enumerate(chars, start=1):
            images.save(os.path.join("fileNameChars", f"char_{idx}.png"), char_img)

    templates = load_templates(TEMPLATES_DIR)
    result = []

    # The ID is always "o" + digits. The "o" is recognized by its height (much lower than
    # the digits). If the 1st box is as high as the digits, the "o" was not found – then
    # every box is a digit and "o" is added in front (box None).
    heights = [b[3] - b[1] + 1 for b in boxes]
    median_h = float(np.median(heights)) if heights else 0
    first_is_o = bool(boxes) and heights[0] < O_MAX_HEIGHT * median_h
    if boxes and not first_is_o:
        result.append((None, "o", "o (missing, added)"))

    for i, (box, crop, char_img) in enumerate(zip(boxes, crops, chars)):
        if i == 0 and first_is_o:
            result.append((box, "o", f"o ({heights[0] / median_h:.0%} of the height)"))
            continue
        digit, reason, holes = classify_by_holes(crop)
        if digit is not None:
            result.append((box, digit, f"rule: {reason}"))
            continue
        width = box[2] - box[0] + 1
        if holes == 0 and width < ONE_MAX_WIDTH:
            result.append((box, "1", f"rule: no hole, {width} px wide"))
            continue
        allowed = NO_HOLE_DIGITS if holes == 0 else DIGITS
        candidates = [(c, t) for c, t in templates if c in allowed] or templates
        result.append((box, ocr_single_char(char_img, candidates), f"templates {allowed}"))
    return result


def count_characters(box):
    """
        How many characters the box holds, from its width.
        Returns (count, how): how = "range a–b" or "estimated" (width outside the ranges
        of CHAR_COUNT_BY_WIDTH: round(width / TYPICAL_CHAR_WIDTH), at least 1).
    """
    width = box[2] - box[0] + 1
    for low, high, count in CHAR_COUNT_BY_WIDTH:
        if low <= width <= high:
            return count, f"range {low}–{high}"
    return max(1, int(round(width / TYPICAL_CHAR_WIDTH))), "estimated"


def find_holes(char_img, min_area=HOLE_MIN_AREA):
    """
        Holes of a character (ink = 255): areas of background completely enclosed by ink.
        Returns a list of dicts: x, y, w, h (box of the hole), ink (share of ink inside
        the hole's box), cy (centre of the hole as a share of the character height).
    """
    h, w = char_img.shape
    ink = np.pad((char_img > 0).astype(np.uint8), 1)          # 1 px of background around
    n, labels, stats, _ = cv2.connectedComponentsWithStats(1 - ink, connectivity=4)
    holes = []
    for i in range(1, n):
        x, y, bw, bh, area = stats[i]
        if x == 0 or y == 0 or x + bw == w + 2 or y + bh == h + 2 or area < min_area:
            continue                                            # outside background or noise
        x, y = x - 1, y - 1
        holes.append({"x": x, "y": y, "w": bw, "h": bh,
                      "ink": float((char_img[y:y + bh, x:x + bw] > 0).mean()),
                      "cy": (y + bh / 2) / h})
    return holes


def longest_line(char_img, axis):
    """
        Longest continuous ink run in any column (axis=0, as a share of the height)
        or in any row (axis=1, as a share of the width).
    """
    ink = (char_img > 0).astype(np.int8)
    lines = ink.T if axis == 0 else ink                       # one line = one column / row
    best = 0
    for line in lines:
        padded = np.concatenate(([0], line, [0]))
        edges = np.flatnonzero(np.diff(padded))
        if len(edges):
            best = max(best, int((edges[1::2] - edges[::2]).max()))
    return best / (char_img.shape[0] if axis == 0 else char_img.shape[1])


def narrowest_width(band):
    """Smallest outer width (first to last ink pixel) over the rows of `band` that have ink."""
    widths = [xs[-1] - xs[0] + 1 for xs in (np.flatnonzero(row) for row in band) if len(xs)]
    return min(widths) if widths else 0


def classify_by_holes(char_img):
    """
        Sure cases decided by the holes of the character (char_img = tight crop, ink = 255):
          2+ holes -> middle band (EIGHT_BAND of the height): 8 if the ink there is one
                      piece (the waist joins both sides) AND the outline is pinched
                      (narrowest outer width < EIGHT_MAX_WAIST of the width);
                      otherwise 0 (e.g. a 0 crossed by a scratch – joined, but not pinched),
          1 hole   -> tall hole (>= ZERO_MIN_HOLE_HEIGHT) = 0,
                      a continuous ink line through >= FOUR_MIN_LINE of the height
                      (the stem) or of the width (the crossbar) and an empty bottom-left
                      corner (<= FOUR_MAX_CORNER_INK ink) = 4,
                      otherwise 9 if the hole is in the upper half, else 6.
        Returns (digit or None, reason, number of holes).
    """
    h = char_img.shape[0]
    holes = find_holes(char_img)
    if len(holes) >= 2:
        y0, y1 = int(EIGHT_BAND[0] * h), max(int(EIGHT_BAND[0] * h) + 1, int(EIGHT_BAND[1] * h))
        band = (char_img[y0:y1] > 0).astype(np.uint8)
        pieces = cv2.connectedComponents(band, connectivity=8)[0] - 1
        waist = narrowest_width(band) / char_img.shape[1]
        if pieces == 1 and waist < EIGHT_MAX_WAIST:
            return "8", f"{len(holes)} holes, waist {waist:.0%}", len(holes)
        return "0", f"{len(holes)} holes, {pieces} piece(s), waist {waist:.0%}", len(holes)
    if len(holes) == 1:
        hole = holes[0]
        height = hole["h"] / h
        if height >= ZERO_MIN_HOLE_HEIGHT:
            return "0", f"1 hole {height:.0%} high", 1
        stem, bar = longest_line(char_img, axis=0), longest_line(char_img, axis=1)
        hh, ww = char_img.shape
        corner = float((char_img[int(FOUR_CORNER[0] * hh):, :int(FOUR_CORNER[1] * ww)] > 0).mean())
        if (stem >= FOUR_MIN_LINE or bar >= FOUR_MIN_LINE) and corner <= FOUR_MAX_CORNER_INK:
            return "4", f"1 hole, stem {stem:.0%} / bar {bar:.0%}, corner {corner:.0%}", 1
        if hole["cy"] < 0.5:
            return "9", f"1 hole up ({hole['cy']:.0%})", 1
        return "6", f"1 hole down ({hole['cy']:.0%})", 1
    return None, "no hole", 0


def crop_box(img, box):
    x0, y0, x1, y1 = box
    return img[y0:y1 + 1, x0:x1 + 1]


def find_character_boxes(id_img, min_size=20, min_overlap=0.5, max_bottom_drop=MAX_BOTTOM_DROP):
    """
        Step 1. Connected components with at least min_size pixels
        (smaller ones are dust / noise), sorted left → right.

        Pieces of one character are merged: characters in the ID stand side by side
        and never overlap horizontally, so components whose X ranges overlap
        (by at least min_overlap of the narrower one) belong to the same character
        – e.g. a '2' whose top-left tip is cut off by a break in the print.

        Boxes whose bottom lies more than max_bottom_drop px below the median bottom
        of all boxes are dropped (not on the baseline of the ID – junk).
        Boxes of touching characters are split (split_touching).

        Returns a list of boxes [x_min, y_min, x_max, y_max] (inclusive), left → right.
    """
    components, _ = find_components(id_img)
    boxes = sorted(
        ([c.x, c.y, c.x_max, c.y_max] for c in components if c.area >= min_size),
        key=lambda b: b[0],
    )

    merged = []
    for box in boxes:
        if merged:
            last = merged[-1]
            overlap = min(last[2], box[2]) - max(last[0], box[0]) + 1
            narrower = min(last[2] - last[0], box[2] - box[0]) + 1
            if overlap >= min_overlap * narrower:
                last[0], last[1] = min(last[0], box[0]), min(last[1], box[1])
                last[2], last[3] = max(last[2], box[2]), max(last[3], box[3])
                continue
        merged.append(list(box))

    if len(merged) >= 3 and max_bottom_drop is not None:
        baseline = float(np.median([b[3] for b in merged]))
        merged = [b for b in merged if b[3] <= baseline + max_bottom_drop]
    return split_touching(id_img, merged)


def split_touching(id_img, boxes):
    """
        Touching characters form one box (e.g. "778", "34"). A box holding N > 1 characters
        (count_characters, by its width) is cut into N parts of equal width; every part
        gets a tight box around its own ink (rows / columns without ink are dropped).
    """
    result = []
    for box in boxes:
        count, _ = count_characters(box)
        if count <= 1:
            result.append(box)
            continue
        x0, y0, x1, y1 = box
        width = x1 - x0 + 1
        for k in range(count):
            px0 = x0 + int(round(k * width / count))
            px1 = x0 + int(round((k + 1) * width / count)) - 1
            part = id_img[y0:y1 + 1, px0:px1 + 1] > 0
            rows, cols = np.flatnonzero(part.any(axis=1)), np.flatnonzero(part.any(axis=0))
            if len(rows) == 0:
                continue
            result.append([px0 + int(cols[0]), y0 + int(rows[0]), px0 + int(cols[-1]), y0 + int(rows[-1])])
    return result


def extract_characters(id_img, min_size=20, min_overlap=0.5):
    """Character images cropped to their boxes (see find_character_boxes), left → right."""
    return [crop_box(id_img, b) for b in find_character_boxes(id_img, min_size, min_overlap)]


def normalize_characters(chars):
    """
        Step 2. Scales all characters to a common size (max height × max width),
        keeping proportions, centered on a black background.

        Proportions are kept on purpose: a narrow '1' stays narrow instead of
        being stretched to the width of '0', which helps the matching.
    """
    if not chars:
        return []

    max_h = max(c.shape[0] for c in chars)
    max_w = max(c.shape[1] for c in chars)

    normalized = []
    for img in chars:
        h, w = img.shape

        # Largest scale that still fits into max_w × max_h
        scale = min(max_w / w, max_h / h)
        new_w, new_h = int(w * scale), int(h * scale)

        resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

        # Center on a black canvas of the common size
        canvas = np.zeros((max_h, max_w), dtype=np.uint8)
        y_off = (max_h - new_h) // 2
        x_off = (max_w - new_w) // 2
        canvas[y_off:y_off + new_h, x_off:x_off + new_w] = resized
        normalized.append(canvas)

    return normalized


@cache
def load_templates(templates_dir):
    """
        Loads the character templates. Cached: read from disk only once per run.
        Returns a list of (character, image), e.g. [('0', img), ('1', img), ...].
    """
    templates = []
    for name in os.listdir(templates_dir):
        if not name.endswith(".png"):
            continue
        tmpl = cv2.imread(os.path.join(templates_dir, name), cv2.IMREAD_GRAYSCALE)
        if tmpl is not None:
            templates.append((name[:-len(".png")], tmpl))
    return templates


def ocr_single_char(char_img, templates):
    """
        Step 3. Returns the template character with the lowest MSE.
        The character is resized to each template's size before comparing.
    """
    best_char = None
    best_score = float("inf")

    for char, tmpl in templates:
        resized = cv2.resize(char_img, (tmpl.shape[1], tmpl.shape[0]), interpolation=cv2.INTER_AREA)
        score = compute_mse(resized, tmpl)
        if score < best_score:
            best_score = score
            best_char = char

    return best_char
