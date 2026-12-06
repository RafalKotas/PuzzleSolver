import numpy as np
from collections import deque

def detect_difficulty_from_stars(stars_img,
                                 min_size=80,
                                 max_size=155):
    """
        stars_img – binary image stars_area.png
        Returns the difficulty as a float (np. 1.0, 2.0, 3.0)
    """

    h, w = stars_img.shape

    visited = np.zeros((h, w), dtype=bool)
    components = []

    # 1. Connected components
    for y in range(h):
        for x in range(w):
            if stars_img[y, x] == 255 and not visited[y, x]:
                queue = deque()
                queue.append((y, x))
                visited[y, x] = True
                comp = [(y, x)]

                while queue:
                    cy, cx = queue.popleft()

                    for dy, dx in [(1,0), (-1,0), (0,1), (0,-1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w:
                            if stars_img[ny, nx] == 255 and not visited[ny, nx]:
                                visited[ny, nx] = True
                                queue.append((ny, nx))
                                comp.append((ny, nx))

                components.append(comp)

    # 2. filter only stars
    star_count = 0

    for comp in components:
        ys = [p[0] for p in comp]
        xs = [p[1] for p in comp]

        height = max(ys) - min(ys) + 1
        width  = max(xs) - min(xs) + 1

        if min_size <= width <= max_size and min_size <= height <= max_size:
            star_count += 1

    # 3. return difficulty as float
    return float(star_count)