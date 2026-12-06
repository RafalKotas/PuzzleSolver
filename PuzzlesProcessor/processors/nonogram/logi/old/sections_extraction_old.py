import cv2
import os
import numpy as np
from collections import deque

def extract_stars_area(bin_full, start_point, left_then_high, high_then_left, output_dir, base_name):
    x1 = start_point[0]
    y1 = start_point[1]

    x2 = high_then_left[0]
    y2 = left_then_high[1]

    x_min, x_max = sorted([x1, x2])
    y_min, y_max = sorted([y1, y2])

    stars_crop = bin_full[y_min:y_max, x_min:x_max]

    # FINAL OUTPUT: one file in main folder
    ocr_dir = os.path.join(output_dir, "OCR")
    os.makedirs(ocr_dir, exist_ok=True)

    out_path = os.path.join(ocr_dir, "stars_area.png")
    cv2.imwrite(out_path, stars_crop)
    return out_path

def extract_rows_sequences_area(bin_full, left_then_high, high_then_left, lowest_point, output_dir, base_name):
    """
        Extracts the area containing row clue sequences.

        Boundaries:
            x_min = 0 (extend fully to the left for safety)
            x_max = max(red.x, blue.x)
            y_min = red.y
            y_max = lowest grid point (bottom of the puzzle)
    """

    x_min = 0
    x_max = max(left_then_high[0], high_then_left[0])

    y_min = left_then_high[1]      # horizontal line through the red point
    y_max = lowest_point[1]        # lowest detected grid point

    rows_crop = bin_full[y_min:y_max, x_min:x_max]

    ocr_dir = os.path.join(output_dir, "OCR")
    os.makedirs(ocr_dir, exist_ok=True)

    out_path = os.path.join(ocr_dir, "rows_area.png")
    cv2.imwrite(out_path, rows_crop)
    return out_path

def extract_columns_sequences_area(bin_full, left_then_high, high_then_left, rightmost_point, output_dir, base_name):
    """
        Extracts the area containing column clue sequences (top clues).

        Boundaries:
            y_min = 0
            y_max = red.y
            x_min = blue.x
            x_max = rightmost_point.x
    """

    x_min = high_then_left[0]      # blue point
    x_max = rightmost_point[0]     # rightmost grid point

    y_min = 0
    y_max = left_then_high[1]      # red point

    # Ensure valid ranges
    x_min, x_max = sorted([x_min, x_max])
    y_min, y_max = sorted([y_min, y_max])

    cols_crop = bin_full[y_min:y_max, x_min:x_max]

    ocr_dir = os.path.join(output_dir, "OCR")
    os.makedirs(ocr_dir, exist_ok=True)

    out_path = os.path.join(ocr_dir, "columns_area.png")
    cv2.imwrite(out_path, cols_crop)
    return out_path

def extract_id_area(bin_full, lowest_point, output_dir,
                    min_width=12, min_height=30):
    """
        Extracts the ID area below the puzzle.
        Only keeps connected components that match the expected size of characters.
    """

    h, w = bin_full.shape
    y_start = lowest_point[1] + 1

    if y_start >= h:
        return None

    id_region = bin_full[y_start:h, :]

    # --- 1. Connected components ---
    visited = np.zeros(id_region.shape, dtype=bool)
    components = []

    height, width = id_region.shape

    for y in range(height):
        for x in range(width):
            if id_region[y, x] == 255 and not visited[y, x]:
                queue = deque()
                queue.append((y, x))
                visited[y, x] = True
                comp = [(y, x)]

                while queue:
                    cy, cx = queue.popleft()

                    for dy, dx in [(1,0), (-1,0), (0,1), (0,-1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < height and 0 <= nx < width:
                            if id_region[ny, nx] == 255 and not visited[ny, nx]:
                                visited[ny, nx] = True
                                queue.append((ny, nx))
                                comp.append((ny, nx))

                components.append(comp)

    # --- 2. Filter only components that look like characters ---
    valid_pixels = []

    for comp in components:
        ys = [p[0] for p in comp]
        xs = [p[1] for p in comp]

        width = max(xs) - min(xs) + 1
        height = max(ys) - min(ys) + 1

        if width >= min_width and height >= min_height:
            valid_pixels.extend(comp)

    if not valid_pixels:
        return None

    # --- 3. Bounding box around valid character pixels ---
    ys = [p[0] for p in valid_pixels]
    xs = [p[1] for p in valid_pixels]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    id_crop = id_region[min_y:max_y+1, min_x:max_x+1]

    ocr_dir = os.path.join(output_dir, "OCR")
    os.makedirs(ocr_dir, exist_ok=True)

    out_path = os.path.join(ocr_dir, "id_area.png")
    cv2.imwrite(out_path, id_crop)
    return out_path

def extract_columns_from_sequences_area(cols_img, output_dir, base_name,
                                   min_height=50,
                                   max_width=12):
    """
        Detects columns by finding vertical grid lines.
        Each grid line:
            - has height >= min_height
            - has width <= max_width
        A column = the region between grid line N and grid line N+1.
    """

    h, w = cols_img.shape

    # 1. Find connected components of white pixels (potential vertical lines)
    visited = np.zeros((h, w), dtype=bool)
    components = []

    for y in range(h):
        for x in range(w):
            if cols_img[y, x] == 255 and not visited[y, x]:
                queue = deque()
                queue.append((y, x))
                visited[y, x] = True
                comp = [(y, x)]

                while queue:
                    cy, cx = queue.popleft()

                    for dy, dx in [(1,0), (-1,0), (0,1), (0,-1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w:
                            if cols_img[ny, nx] == 255 and not visited[ny, nx]:
                                visited[ny, nx] = True
                                queue.append((ny, nx))
                                comp.append((ny, nx))

                components.append(comp)

    # 2. Keep only components that match grid line dimensions
    grid_lines = []

    for comp in components:
        ys = [p[0] for p in comp]
        xs = [p[1] for p in comp]

        height = max(ys) - min(ys) + 1
        width = max(xs) - min(xs) + 1

        if height >= min_height and width <= max_width:
            grid_lines.append((min(xs), max(xs)))

    if len(grid_lines) < 2:
        # print("Not enough grid lines detected.")
        return

    # 3. Sort lines by X
    grid_lines.sort(key=lambda x: x[0])

    # print("Detected grid lines:", grid_lines)

    # 4. Extract columns between consecutive grid lines
    cols_output_dir = os.path.join(output_dir, "columns_sequences")
    os.makedirs(cols_output_dir, exist_ok=True)

    col_index = 1
    for i in range(len(grid_lines) - 1):
        x1 = grid_lines[i][1]  # max X of line N
        x2 = grid_lines[i + 1][0]  # min X of line N+1

        # ensure range is correct
        if x2 <= x1:
            continue

        crop = cols_img[:, x1:x2]

        out_path = os.path.join(cols_output_dir, f"{base_name}_col_{col_index}.png")
        cv2.imwrite(out_path, crop)
        # print(f"Saved column {col_index}: {out_path}")

        col_index += 1