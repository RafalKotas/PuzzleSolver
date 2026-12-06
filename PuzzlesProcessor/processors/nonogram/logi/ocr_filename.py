"""
OCR of the puzzle name from the area below the grid (e.g. 'o11539').

Steps:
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


def read_filename(id_img, images=None):
    """
        id_img – binary image of the ID area (white characters on black).
        images – optional DebugImages; saves fileNameChars/char_N.png.
        Returns e.g. 'o11539' ('' if no characters were found).
    """
    # 1–2. Characters, scaled to a common size
    chars = normalize_characters(extract_characters(id_img))

    if images is not None:
        for idx, char_img in enumerate(chars, start=1):
            images.save(os.path.join("fileNameChars", f"char_{idx}.png"), char_img)

    # 3. Template matching
    templates = load_templates(TEMPLATES_DIR)
    recognized = [ocr_single_char(c, templates) for c in chars]

    # HARD-CODE: the first character is always 'o'
    # ('o' and '0' look almost the same, so matching alone cannot tell them apart)
    if recognized:
        recognized[0] = "o"

    return "".join(recognized)


def extract_characters(id_img, min_size=20):
    """
        Step 1. Connected components with at least min_size pixels
        (smaller ones are dust / noise), sorted left → right.
        Returns a list of character images cropped to their bounding boxes.
    """
    components, _ = find_components(id_img)
    chars = sorted((c for c in components if c.area >= min_size), key=lambda c: c.x)
    return [id_img[c.y:c.y_max + 1, c.x:c.x_max + 1] for c in chars]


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