import numpy as np
import math

import cv2

def find_largest_component(bin_img):
    num, labels, stats, centroids = cv2.connectedComponentsWithStats(bin_img)

    max_area = -1
    max_idx = -1

    for i in range(1, num):
        x, y, w, h, area = stats[i]
        if area > max_area:
            max_area = area
            max_idx = i

    x, y, w, h, area = stats[max_idx]
    return (x, y, w, h), labels == max_idx

def extract_largest_component_region(bin_img, bbox):
    x, y, w, h = bbox
    return bin_img[y:y+h, x:x+w], (x, y)

def binarize_logi_mix(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    gray = cv2.GaussianBlur(gray, (5, 5), 0)

    bin_img = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        35,
        10    # constant
    )

    return bin_img

def clean_binary_image(bin_img):
    num, labels, stats, _ = cv2.connectedComponentsWithStats(bin_img)

    # Identify the largest connected component (the puzzle frame).
    max_area = 0
    max_idx = 0
    for i in range(1, num):
        area = stats[i][4]
        if area > max_area:
            max_area = area
            max_idx = i

    cleaned = np.zeros_like(bin_img)

    # Preserve the largest component (the frame).
    cleaned[labels == max_idx] = 255

    for i in range(1, num):
        if i == max_idx:
            continue

        x, y, w, h, area = stats[i]

        # Remove small components (noise).
        if w < 15 or h < 15:
            continue

        # Preserve all other meaningful components (digits, dots, stars).
        cleaned[labels == i] = 255

    return cleaned

def find_white_frame(bin_img):
    """
    Find the largest white connected component, which corresponds to the puzzle frame.
    """
    num, labels, stats, centroids = cv2.connectedComponentsWithStats(bin_img)

    max_area = -1
    best = None

    for i in range(1, num):
        x, y, w, h, area = stats[i]
        if area > max_area:
            max_area = area
            best = (x, y, w, h)

    x, y, w, h = best
    return {"x_min": x, "x_max": x+w, "y_min": y, "y_max": y+h}

# The flood fill must cover the paper around the grid; a fill smaller than this part of the
# image started on ink or inside a closed shape (e.g. the hole of a "6"), not on the paper.
BACKGROUND_MIN_SHARE = 0.2
BACKGROUND_SEED_STEP = 10     # px between the next seeds tried along the row


def background_seeds(shape, white_frame):
    """
    Seed points for the flood fill of the paper, in the order they are tried:
      1. just outside the right side of the frame, at half its height (as before),
      2. further right along the same row, every BACKGROUND_SEED_STEP px,
      3. the corners of the image.
    """
    h, w = shape
    seed_x = min(w - 1, white_frame["x_max"] + 2)
    seed_y = (white_frame["y_min"] + white_frame["y_max"]) // 2
    for x in range(seed_x, w, BACKGROUND_SEED_STEP):
        yield x, seed_y
    yield from ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2))


def find_small_black_background_pixels(bin_img, white_frame):
    """
    Return a mask of the black background (paper) outside the puzzle frame, found by
    flood-filling it from a seed point. Background components (filename, stars, clues)
    are the holes in this mask.

    The 1st seed lies just right of the frame at half its height. When that point is ink
    (e.g. piramids logiMix 2022/09/50_2: a clue "3" on the right side lies there), the fill
    covered only that digit and no components were found. So the seed must be paper (0)
    and the fill must cover at least BACKGROUND_MIN_SHARE of the image; otherwise the next
    seed from background_seeds is tried.
    """
    h, w = bin_img.shape
    min_area = BACKGROUND_MIN_SHARE * h * w
    best = None
    for x, y in background_seeds((h, w), white_frame):
        if bin_img[y, x] != 0:
            continue                                    # ink, not paper
        ff = bin_img.copy()
        mask = np.zeros((h + 2, w + 2), np.uint8)
        cv2.floodFill(ff, mask, (int(x), int(y)), 128)
        small_black_mask = (ff == 128).astype(np.uint8)
        area = int(small_black_mask.sum())
        if area >= min_area:
            return small_black_mask
        if best is None or area > best.sum():
            best = small_black_mask
    return best if best is not None else np.zeros((h, w), np.uint8)

def find_black_components_on_mask(mask_img):
    """
    Given a 0/255 mask image, detect connected black components (after inversion).
    The largest component corresponds to background and is ignored.
    """

    # Invert mask: black → white, white → black.
    inv = cv2.bitwise_not(mask_img)

    num, labels, stats, centroids = cv2.connectedComponentsWithStats(inv)

    components = []

    # Identify the largest component (background).
    max_area = -1
    max_idx = -1
    for i in range(1, num):
        x, y, w, h, area = stats[i]
        if area > max_area:
            max_area = area
            max_idx = i

    for i in range(1, num):
        if i == max_idx:
            continue  # Skip background component.

        x, y, w, h, area = stats[i]
        if area < 20:
            continue # Skip tiny noise.

        comp_mask = (labels == i).astype(np.uint8)

        components.append({
            "bbox": (x, y, w, h),
            "center": (int(centroids[i][0]), int(centroids[i][1])),
            "mask": comp_mask,
            "area": area
        })

    return components

def compute_angle_from_filename_bbox_center(filename_components):
    """
    Compute the rotation angle of the puzzle using the centers of the first and last filename digits.
    Component 0 is 'w' and is ignored. Components 1..5 are numeric digits.
    """

    # Sort components by x-coordinate.
    comps = sorted(filename_components, key=lambda c: c["center"][0])

    # Use bounding boxes of the first and last digits (skip 'w').
    x1, y1, w1, h1 = comps[1]["bbox"]   # first digit
    x2, y2, w2, h2 = comps[-1]["bbox"]  # last digit

    # Compute geometric centers of both digits.
    cx1 = x1 + w1 / 2
    cy1 = y1 + h1 / 2

    cx2 = x2 + w2 / 2
    cy2 = y2 + h2 / 2

    dx = cx2 - cx1
    dy = cy2 - cy1

    # Compute angle in degrees.
    angle_rad = math.atan2(dy, dx)
    angle_deg = angle_rad * 180.0 / math.pi

    return angle_deg

def rotate_image(img, angle, pad=False):
    """
    Rotates a binary image (ink = 255, paper = 0) by angle degrees around its centre.

    pad=False: the output has the size of the input, so content near the image border
               (e.g. the filename in the bottom right corner) can be cut off.
    pad=True:  the image is first extended on every side by the largest distance a
               pixel can move during the rotation (paper, 0), so nothing is lost;
               the output is larger than the input.
    """
    if pad:
        h, w = img.shape[:2]
        margin = int(math.ceil(0.5 * max(h, w) * abs(math.sin(math.radians(angle))))) + 2
        img = cv2.copyMakeBorder(img, margin, margin, margin, margin, cv2.BORDER_CONSTANT, value=0)
    h, w = img.shape[:2]
    rotation_matrix = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    rotated = cv2.warpAffine(img, rotation_matrix, (w, h), flags=cv2.INTER_NEAREST)
    return (rotated > 127).astype(np.uint8) * 255
