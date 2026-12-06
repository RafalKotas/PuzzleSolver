import math
import os
import cv2

def find_filename_group(components, max_dist=50, expected_count=6):
    """
    Find a connected group of components representing the filename (e.g., 'w05433').
    Components are connected if their centers are within max_dist of each other.
    The function returns the group containing exactly expected_count components.
    If no such group exists, the largest connected group is returned as fallback.
    """

    # Build adjacency list: connect components whose centers are within max_dist.
    n = len(components)
    adj = [[] for _ in range(n)]

    for i in range(n):
        xi, yi = components[i]["center"]
        for j in range(i+1, n):
            xj, yj = components[j]["center"]
            dist = math.hypot(xi - xj, yi - yj)
            if dist <= max_dist:
                adj[i].append(j)
                adj[j].append(i)

    # Perform DFS/BFS to find connected groups of components.
    visited = [False] * n
    groups = []

    for i in range(n):
        if visited[i]:
            continue

        stack = [i]
        visited[i] = True
        group = [i]

        while stack:
            u = stack.pop()
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    stack.append(v)
                    group.append(v)

        groups.append(group)

    # Prefer the group with exactly expected_count components.
    for g in groups:
        if len(g) == expected_count:
            return [components[idx] for idx in g]

    # Fallback: return the largest connected group.
    largest = max(groups, key=len)
    return [components[idx] for idx in largest]

def sort_filename_digits(digits):
    return sorted(digits, key=lambda d: d["bbox"][0])

def extract_full_filename_crop(img, digits_sorted, out_dir):
    filename_dir = os.path.join(out_dir, "filename")
    ensure_dir(filename_dir)

    xs = []
    ys = []

    for d in digits_sorted:
        x, y, w, h = d["bbox"]
        xs.extend([x, x + w])
        ys.extend([y, y + h])

    min_x = min(xs)
    max_x = max(xs)
    min_y = min(ys)
    max_y = max(ys)

    crop = img[min_y:max_y, min_x:max_x]
    cv2.imwrite(os.path.join(filename_dir, "filename_region.png"), crop)

    return min_x, min_y, max_x, max_y

def save_individual_filename_digits(img, digits_sorted, out_dir):
    filename_dir = os.path.join(out_dir, "filename")
    ensure_dir(filename_dir)

    for idx, d in enumerate(digits_sorted):
        x, y, w, h = d["bbox"]
        crop = img[y:y+h, x:x+w]
        cv2.imwrite(os.path.join(filename_dir, f"filename_digit_{idx}.png"), crop)

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)