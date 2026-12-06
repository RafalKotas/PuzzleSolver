import numpy as np

def trim_edges(img, max_trim=10, white_threshold=2):
    """
        Removes white pixels from the edge of a column, but does not truncate the digits.
        white_threshold – maximum number of white pixels to consider an edge as noise.
    """

    h, w = img.shape

    left = 0
    right = w
    top = 0
    bottom = h

    # Trim left
    for i in range(max_trim):
        if left < right - 1 and np.sum(img[:, left] == 255) <= white_threshold:
            left += 1
        else:
            break

    # Trim right
    for i in range(max_trim):
        if right - 1 > left and np.sum(img[:, right - 1] == 255) <= white_threshold:
            right -= 1
        else:
            break

    # Trim top
    for i in range(max_trim):
        if top < bottom - 1 and np.sum(img[top, :] == 255) <= white_threshold:
            top += 1
        else:
            break

    # Trim bottom
    for i in range(max_trim):
        if bottom - 1 > top and np.sum(img[bottom - 1, :] == 255) <= white_threshold:
            bottom -= 1
        else:
            break

    if left >= right or top >= bottom:
        return img

    return img[top:bottom, left:right]

def group_raw_line_pixels(line_xs, max_gap=3):
    """
        line_xs – a list of Xs where a vertical run >= 60px was detected

        Returns a list of groups; neighbouring Xs at most max_gap apart belong to one line.
        max_gap > 1 because a thin, broken line on a scan can have a gap in its middle
        column (e.g. Xs 599 and 601 detected, 600 not) – it is still one line.
    """

    if not line_xs:
        return []

    line_xs = sorted(line_xs)
    groups = []
    current = [line_xs[0]]

    for x in line_xs[1:]:
        if x - current[-1] <= max_gap:
            current.append(x)
        else:
            groups.append(current)
            current = [x]

    groups.append(current)
    return groups

def compute_group_medians(groups):
    """
        Returns a list of X medians for each group of vertical lines.
    """
    medians = []
    for g in groups:
        medians.append(int(np.median(g)))
    return medians


def compute_base_spacing(medians, min_cell=20, tolerance_ratio=0.06, min_share=0.8):
    """
        Typical distance between neighbouring grid lines (the cell size).

        Gaps between detected lines are either one cell (s), several cells
        (k·s, where thin lines were too faint to detect) or garbage (a short
        gap next to a falsely detected line). So we look for the LARGEST spacing s
        that explains at least min_share of the gaps as k·s (k = 1, 2, ...),
        within tolerance_ratio·s. The result is the median of d / k of the
        explained gaps.

        Gaps below min_cell px are ignored (one line detected twice).
        If no spacing explains enough gaps, the mean of the smallest 20% is used.
    """
    if len(medians) < 2:
        return None, []

    diffs = [medians[i+1] - medians[i] for i in range(len(medians)-1)]
    valid = [d for d in diffs if d >= min_cell] or diffs

    candidates = sorted({d / k for d in valid for k in range(1, 7) if d / k >= min_cell}, reverse=True)
    for s in candidates:
        tol = max(3.0, tolerance_ratio * s)
        explained = []
        for d in valid:
            k = round(d / s)
            if k >= 1 and abs(d - k * s) <= tol:
                explained.append(d / k)
        if len(explained) >= min_share * len(valid):
            return int(round(float(np.median(explained)))), diffs

    # fallback: mean of the smallest 20% of the gaps
    k = max(1, len(valid) // 5)
    return int(np.mean(sorted(valid)[:k])), diffs


def reconstruct_medians_with_missing_lines(img, medians, base_spacing, tolerance=3):
    """
        Reconstructs missing lines between detected ones.

        A gap of d pixels holds round(d / base_spacing) cells, so
        round(d / base_spacing) - 1 lines are missing there. They are placed
        evenly inside the gap (each one snapped to a faint line found nearby,
        if there is one).

        Returns:
        - full list of medians (original + added)
        - list of only added medians
    """

    new_medians = [medians[0]]
    missing = []

    for i in range(len(medians) - 1):
        cur = medians[i]
        nxt = medians[i+1]
        diff = nxt - cur

        n_missing = int(round(diff / base_spacing)) - 1 if base_spacing else 0

        for k in range(1, n_missing + 1):
            expected = int(round(cur + k * diff / (n_missing + 1)))

            # We are looking for a faint line in the expected area
            found = search_missing_line_in_interval(
                img,
                expected - tolerance,
                expected + tolerance,
                min_pixels=60
            )

            if found is None:
                # If no white pixels found → we use expected
                found = expected

            missing.append(found)
            new_medians.append(found)

        # Finally, we add the existing median
        new_medians.append(nxt)

    return sorted(set(new_medians)), sorted(missing)


def search_missing_line_in_interval(img, x_start, x_end, min_pixels=60):
    """
        Searches for a vertical line in the interval [x_start, x_end],
        counting all white pixels in each X column.

        Returns the X centroid if a line is found, otherwise None.
    """
    h, w = img.shape
    x_start = max(0, x_start)
    x_end = min(w-1, x_end)

    candidates = []

    for x in range(x_start, x_end + 1):
        count = np.sum(img[:, x] == 255)
        if count >= min_pixels:
            candidates.append(x)

    if not candidates:
        return None

    return int(np.median(candidates))

def reconstruct_missing_groups(img, groups, missing_medians, tolerance=3, min_pixels=20):
    """
        Creates physical groups of Xs for missing medians.
        If there are white pixels near the median, → uses them.
        If not, → creates a single-element group [median].
    """

    h, w = img.shape
    new_groups = list(groups)

    for m in missing_medians:
        x_start = max(0, m - tolerance)
        x_end = min(w - 1, m + tolerance)

        candidates = []
        for x in range(x_start, x_end + 1):
            count = np.sum(img[:, x] == 255)
            if count >= min_pixels:
                candidates.append(x)

        if candidates:
            new_groups.append(candidates)
        else:
            new_groups.append([m])

    # sort groups by median
    new_groups = sorted(new_groups, key=lambda g: np.median(g))

    return new_groups