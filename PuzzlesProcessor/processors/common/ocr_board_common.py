import cv2
import numpy as np

def resize_to_smallest(a, b):
    """
    Resizes both images to the same smallest size.
    a, b: grayscale images
    Returns: (a_resized, b_resized)
    """

    h1, w1 = a.shape
    h2, w2 = b.shape

    target_h = min(h1, h2)
    target_w = min(w1, w2)

    a_resized = cv2.resize(a, (target_w, target_h), interpolation=cv2.INTER_AREA)
    b_resized = cv2.resize(b, (target_w, target_h), interpolation=cv2.INTER_AREA)

    return a_resized, b_resized

def compute_mse(a, b):
    a = a.astype("float")
    b = b.astype("float")
    return np.mean((a - b) ** 2)