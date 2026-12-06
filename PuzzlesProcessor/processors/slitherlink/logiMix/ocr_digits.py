import numpy as np

def classify_digit(bin_img, bbox):
    x, y, w, h = bbox
    digit_mask = bin_img[y:y+h, x:x+w]

    # --- detect '1' by width (on original mask)
    if w < 45:
        return 1

    # --- detect '0' using square flood-fill
    square = extract_digit_square(bin_img, bbox)
    if detect_zero_by_hole(square):
        return 0

    # --- detect '3' using bottom corners (on original mask)
    if is_three_original(digit_mask):
        return 3

    # --- fallback -> '2'
    return 2

def extract_digit_square(bin_img, bbox, margin=5):
    x, y, w, h = bbox

    digit = bin_img[y:y+h, x:x+w]

    size = max(w, h) + 2 * margin
    square = np.zeros((size, size), dtype=np.uint8)

    pad_x = (size - w) // 2
    pad_y = (size - h) // 2

    square[pad_y:pad_y+h, pad_x:pad_x+w] = digit

    return square

def detect_zero_by_hole(square, min_hole_size=900):
    """
    Detect digit '0' by checking for a sufficiently large inner black region
    not connected to the border.
    """

    h, w = square.shape

    # black background mask
    black = (square == 0).astype(np.uint8)

    # flood-fill outer background
    visited = np.zeros_like(black, dtype=np.uint8)
    stack = []

    # push all border black pixels
    for x in range(w):
        if black[0, x]: stack.append((0, x))
        if black[h-1, x]: stack.append((h-1, x))
    for y in range(h):
        if black[y, 0]: stack.append((y, 0))
        if black[y, w-1]: stack.append((y, w-1))

    # BFS/DFS flood fill
    while stack:
        cy, cx = stack.pop()
        if visited[cy, cx]:
            continue
        visited[cy, cx] = 1

        for dy, dx in [(-1,0),(1,0),(0,-1),(0,1)]:
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w:
                if black[ny, nx] and not visited[ny, nx]:
                    stack.append((ny, nx))

    # inner black = black pixels NOT connected to border
    inner_black = (black == 1) & (visited == 0)

    hole_size = int(np.sum(inner_black))

    # require sufficiently large hole
    return hole_size >= min_hole_size

def is_three_original(digit_mask):
    h, w = digit_mask.shape

    # bottom-left 6x6
    bl = digit_mask[h-6:h, 0:6]

    # bottom-right 6x6
    br = digit_mask[h-6:h, w-6:w]

    bl_black = np.mean(bl == 0)
    br_black = np.mean(br == 0)

    return bl_black >= 0.9 and br_black >= 0.9
