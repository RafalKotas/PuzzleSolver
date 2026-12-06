import numpy as np
import cv2

def find_nonogram_grid_bounds(img, target=(238,233,191), tol=8):
    h, w = img.shape[:2]
    mask = np.zeros((h,w), dtype=np.uint8)

    for y in range(h):
        for x in range(w):
            b = img[y,x,0]
            g = img[y,x,1]
            r = img[y,x,2]

            if (abs(int(r)-target[0]) <= tol and
                abs(int(g)-target[1]) <= tol and
                abs(int(b)-target[2]) <= tol):
                mask[y,x] = 1

    ys, xs = np.where(mask == 1)
    if len(xs) == 0:
        return None

    x_min, x_max = xs.min(), xs.max()
    y_min, y_max = ys.min(), ys.max()

    return x_min, x_max, y_min, y_max

def find_white_components(img, thresh=240):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, bin_img = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY)

    num, labels, stats, centroids = cv2.connectedComponentsWithStats(bin_img)

    comps = []
    for i in range(1, num):
        x, y, w, h, area = stats[i]
        cx, cy = centroids[i]

        # --- FILTER: keep only 20x20 components ---
        if w != 20 or h != 20:
            continue

        comps.append({
            "bbox": (x, y, w, h),
            "centroid": (cx, cy),
            "area": area,
            "img": bin_img[y:y+h, x:x+w]
        })

    return comps

def split_row_col_clues(components, x_min, y_min):
    row_clues = []
    col_clues = []

    for comp in components:
        cx, cy = comp["centroid"]

        if cx < x_min:
            row_clues.append(comp)
        elif cy < y_min:
            col_clues.append(comp)

    return row_clues, col_clues

def group_by_coordinate(comps, axis="y", tol=3):
    if axis == "y":
        comps.sort(key=lambda c: c["centroid"][1])
        get_coord = lambda c: c["centroid"][1]
    else:
        comps.sort(key=lambda c: c["centroid"][0])
        get_coord = lambda c: c["centroid"][0]

    groups = []
    current = [comps[0]]

    for c in comps[1:]:
        prev = current[-1]
        if abs(get_coord(c) - get_coord(prev)) <= tol:
            current.append(c)
        else:
            groups.append(current)
            current = [c]

    groups.append(current)
    return groups
