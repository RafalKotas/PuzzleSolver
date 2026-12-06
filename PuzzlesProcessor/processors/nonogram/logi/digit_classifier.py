"""
Digit recognition for Logi / LogiMix clue digits.

Method:
  1. Narrow shapes (width < 20 px) are either a '1' or a fragment
     (piece of a cut digit or of a grid line) – decided by is_one_shape.
  2. Everything else is compared with template digits (k-nearest neighbours):
     the digit is scaled to a fixed size and the k most similar templates
     vote for the label.
  3. If the template folder does not exist, the old rules
     (ocr_digits.classify_digit_by_stats) are used instead.

Templates: TEMPLATES_DIR/<0..9>/*.png – binary digit images (white on black),
e.g. created from digits_dataset by build_digit_templates.py.
A misread digit is fixed by adding its image to the right folder.
"""

import os
from functools import cache

import cv2
import numpy as np

from processors.nonogram.logi.ocr_digits import classify_digit_by_stats, is_one_shape

TEMPLATES_DIR = "data/nonogram/templates/logi_digits"

NARROW_WIDTH = 20        # narrower shapes: '1' or a fragment
NORM_W, NORM_H = 20, 28  # common size used to compare digits
K = 3                    # number of nearest templates that vote


def normalize_digit(img):
    """
        Scales the digit to height NORM_H keeping its proportions and centers it
        on a NORM_W × NORM_H black canvas. Returns a flat float vector (0..1).
        Keeping proportions matters: a narrow '1' must stay narrow.
    """
    h, w = img.shape
    new_w = max(1, min(NORM_W, int(round(w * NORM_H / h))))
    resized = cv2.resize(img, (new_w, NORM_H), interpolation=cv2.INTER_AREA)

    canvas = np.zeros((NORM_H, NORM_W), np.float32)
    x0 = (NORM_W - new_w) // 2
    canvas[:, x0:x0 + new_w] = resized / 255.0
    return canvas.ravel()


@cache
def load_templates(templates_dir=TEMPLATES_DIR):
    """
        Loads all template digits once per run.
        Returns (vectors, labels, squared norms) or None if the folder does not exist.
    """
    if not os.path.isdir(templates_dir):
        return None

    vectors, labels = [], []
    for digit in range(10):
        digit_dir = os.path.join(templates_dir, str(digit))
        if not os.path.isdir(digit_dir):
            continue
        for name in os.listdir(digit_dir):
            if not name.endswith(".png"):
                continue
            img = cv2.imread(os.path.join(digit_dir, name), cv2.IMREAD_GRAYSCALE)
            if img is not None:
                vectors.append(normalize_digit(img))
                labels.append(digit)

    if not vectors:
        return None

    vectors = np.array(vectors)
    return vectors, np.array(labels), (vectors ** 2).sum(axis=1)


def classify_by_templates(img, templates, k=K):
    """Label voted by the k most similar templates (squared pixel distance)."""
    vectors, labels, norms = templates
    v = normalize_digit(img)
    dist = norms - 2 * vectors @ v + v @ v
    nearest = np.argpartition(dist, k)[:k] if len(dist) > k else np.arange(len(dist))
    votes = np.bincount(labels[nearest], minlength=10)
    return int(votes.argmax())


def classify_digit(img):
    """One digit image -> 0..9, or None if the shape is a fragment, not a digit."""
    h, w = img.shape

    # 1 → narrow; any other narrow shape is a fragment
    if w < NARROW_WIDTH:
        return 1 if is_one_shape(img) else None

    templates = load_templates()
    if templates is None:
        return classify_digit_by_stats(img)      # fallback: rule-based recognition
    return classify_by_templates(img, templates)


def classify_number(digit_images):
    """
        Digit images (left → right) -> int, e.g. [img_1, img_2] -> 12.
        Fragments (classified as None) are skipped; returns None if nothing is left.
    """
    digits = [classify_digit(img) for img in digit_images]
    digits = [d for d in digits if d is not None]
    if not digits:
        return None

    value = 0
    for d in digits:
        value = value * 10 + d
    return value
