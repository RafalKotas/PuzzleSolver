import cv2
import os
import numpy as np
from collections import deque
from processors.common.ocr_board_common import compute_mse

def extract_filename_characters(id_img, output_dir, min_size=20):
    """
        Extracts all characters from id_area.png as separate files.
        Each character is a separate connected component.
        We save them to the fileNameChars/ folder.
    """

    h, w = id_img.shape

    visited = np.zeros((h, w), dtype=bool)
    components = []

    # 1. Connected components
    for y in range(h):
        for x in range(w):
            if id_img[y, x] == 255 and not visited[y, x]:
                queue = deque()
                queue.append((y, x))
                visited[y, x] = True
                comp = [(y, x)]

                while queue:
                    cy, cx = queue.popleft()

                    for dy, dx in [(1,0), (-1,0), (0,1), (0,-1)]:
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w:
                            if id_img[ny, nx] == 255 and not visited[ny, nx]:
                                visited[ny, nx] = True
                                queue.append((ny, nx))
                                comp.append((ny, nx))

                # minimum pixel filter
                if len(comp) >= min_size:
                    components.append(comp)

    # 2. Sorting characters by X (so they are in order)
    comps_sorted = []
    for comp in components:
        xs = [p[1] for p in comp]
        comps_sorted.append((min(xs), comp))  # sort key = min_x

    comps_sorted.sort(key=lambda x: x[0])

    # 3. Folder output
    chars_dir = os.path.join(output_dir, "fileNameChars")
    os.makedirs(chars_dir, exist_ok=True)

    # 4. Characters save
    for idx, (_, comp) in enumerate(comps_sorted, start=1):
        ys = [p[0] for p in comp]
        xs = [p[1] for p in comp]

        min_y, max_y = min(ys), max(ys)
        min_x, max_x = min(xs), max(xs)

        char_crop = id_img[min_y:max_y+1, min_x:max_x+1]

        out_path = os.path.join(chars_dir, f"char_{idx}.png")
        cv2.imwrite(out_path, char_crop)

        #print(f"Saved filename character: {out_path}")

def normalize_characters_for_ocr(chars_dir):
    """
    Normalizes characters to a common size:
    - preserves original colors (white characters on a black background)
    - does not invert colors
    - does not change character proportions
    - centers on a black background
    """

    # 1. Load all characters
    char_files = sorted(
        [f for f in os.listdir(chars_dir) if f.startswith("char_") and f.endswith(".png")],
        key=lambda x: int(x.replace("char_", "").replace(".png", ""))
    )

    chars = []
    sizes = []

    for f in char_files:
        path = os.path.join(chars_dir, f)
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)

        if img is None:
            continue

        # img: 255 = white char, 0 = black background
        h, w = img.shape
        chars.append((f, img))
        sizes.append((h, w))

    if not chars:
        return

    # 2. Find max height and max width
    max_h = max(h for h, w in sizes)
    max_w = max(w for h, w in sizes)

    # 3. Normalize each character
    for f, img in chars:
        h, w = img.shape

        # scaling while maintaining proportions
        scale = min(max_w / w, max_h / h)
        new_w = int(w * scale)
        new_h = int(h * scale)

        resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

        # canvas black background
        canvas = np.zeros((max_h, max_w), dtype=np.uint8)

        # centering
        y_off = (max_h - new_h) // 2
        x_off = (max_w - new_w) // 2

        canvas[y_off:y_off+new_h, x_off:x_off+new_w] = resized

        # save
        out_path = os.path.join(chars_dir, f)
        cv2.imwrite(out_path, canvas)

def ocr_filename_chars(output_dir):
    """
    In the output/.../fileNameChars folder we have char_1.png, char_2.png...
    Returns string np. 'o11539'
    """

    chars_dir = os.path.join(output_dir, "fileNameChars")
    if not os.path.isdir(chars_dir):
        #print("No fileNameChars folder found.")
        return None

    print("CWD:", os.getcwd())

    templates_dir = "data/nonogram/templates/logi_nonograms/filename_chars"

    # collect files in order
    char_files = sorted(
        [f for f in os.listdir(chars_dir) if f.startswith("char_") and f.endswith(".png")],
        key=lambda x: int(x.replace("char_", "").replace(".png", ""))
    )

    result = ""

    for idx, f in enumerate(char_files, start=1):
        path = os.path.join(chars_dir, f)
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)

        if img is None:
            continue

        recognized = ocr_single_char(img, templates_dir)

        # 🔥 HARD‑CODE: first sign is always 'o'
        if idx == 1:
            recognized = "o"

        result += recognized

    return result

def ocr_single_char(char_img, templates_dir):
    """
    char_img – character image (binary)
    templates_dir – folder with templates of numbers and 'o'
    """

    best_char = None
    best_score = float("inf")

    # templates list
    template_files = [f for f in os.listdir(templates_dir) if f.endswith(".png")]

    for tf in template_files:
        template_path = os.path.join(templates_dir, tf)
        tmpl = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)

        if tmpl is None:
            continue

        # size adjustment
        resized = cv2.resize(char_img, (tmpl.shape[1], tmpl.shape[0]), interpolation=cv2.INTER_AREA)

        score = compute_mse(resized, tmpl)

        if score < best_score:
            best_score = score
            best_char = tf.replace(".png", "")

    return best_char