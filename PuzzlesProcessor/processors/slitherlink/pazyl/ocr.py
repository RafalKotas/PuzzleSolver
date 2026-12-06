import cv2
import numpy as np
import os

TARGET_SIZE = (44, 44)

def load_slitherlink_templates():
    base = "data/slitherlink/pazyl/templates"

    mapping = {
        "empty.png": -1,
        "0.png": 0,
        "1.png": 1,
        "2.png": 2,
        "3.png": 3
    }

    templates = {}
    for file_name, val in mapping.items():
        path = os.path.join(base, file_name)
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)

        # size normalization
        img = cv2.resize(img, TARGET_SIZE, interpolation=cv2.INTER_NEAREST)

        templates[val] = img.astype(np.float32)

    return templates


SL_TEMPLATES = load_slitherlink_templates()


def mse(a, b):
    # Mean Squared Error
    diff = a.astype(np.float32) - b.astype(np.float32)
    return np.mean(diff * diff)


def classify_slitherlink_cell(cell_img):
    gray = cv2.cvtColor(cell_img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, TARGET_SIZE, interpolation=cv2.INTER_NEAREST)
    gray = gray.astype(np.float32)

    best_val = None
    best_mse = 1e18

    for val, tmpl in SL_TEMPLATES.items():
        score = mse(gray, tmpl)
        if score < best_mse:
            best_mse = score
            best_val = val

    return best_val
