import cv2
import numpy as np

def find_slitherlink_cells(img):
    # slitherlink beige mask
    lower = np.array([206, 226, 230])  # B, G, R
    upper = np.array([226, 246, 250])
    mask = cv2.inRange(img, lower, upper)

    num, labels, stats, centroids = cv2.connectedComponentsWithStats(mask)

    cells = []
    for i in range(1, num):
        x, y, w, h, area = stats[i]

        # beige fields have ~43–44 px
        if not (40 <= w <= 48 and 40 <= h <= 48):
            continue

        cx, cy = centroids[i]
        cell_img = img[y:y+h, x:x+w]

        cells.append({
            "bbox": (x, y, w, h),
            "centroid": (cx, cy),
            "img": cell_img
        })

    return cells
