import cv2
import os
import numpy as np

TEMPLATE_DIR = "data/nonogram/templates/pazyl/sequences_lengths"

def load_number_templates(template_dir="data/nonogram/templates/pazyl/sequences_lengths"):
    templates = {}
    for file_name in os.listdir(template_dir):
        if not file_name.endswith(".png"):
            continue
        number = int(os.path.splitext(file_name)[0])
        img = cv2.imread(os.path.join(template_dir, file_name), cv2.IMREAD_GRAYSCALE)
        templates[number] = img
    return templates

NUMBER_TEMPLATES = load_number_templates()



def classify_number_template(img):
    best_num = None
    best_diff = 999999

    for num, tmpl in NUMBER_TEMPLATES.items():
        if img.shape != tmpl.shape:
            continue

        diff = np.sum(img != tmpl)

        if diff < best_diff:
            best_diff = diff
            best_num = num

        if diff == 0:
            return num

    return best_num

