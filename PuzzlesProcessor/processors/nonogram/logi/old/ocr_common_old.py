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
        if np.sum(img[:, left] == 255) <= white_threshold:
            left += 1
        else:
            break

    # Trim right
    for i in range(max_trim):
        if np.sum(img[:, right - 1] == 255) <= white_threshold:
            right -= 1
        else:
            break

    # Trim top
    for i in range(max_trim):
        if np.sum(img[top, :] == 255) <= white_threshold:
            top += 1
        else:
            break

    # Trim bottom
    for i in range(max_trim):
        if np.sum(img[bottom - 1, :] == 255) <= white_threshold:
            bottom -= 1
        else:
            break

    if left >= right or top >= bottom:
        return img

    return img[top:bottom, left:right]

def group_raw_line_pixels(line_xs):
    """
        line_xs – a list of Xs where a vertical run >= 60px was detected

        Returns a list of groups, where each group is a list of consecutive Xs differing by a maximum of 1.
    """

    if not line_xs:
        return []

    line_xs = sorted(line_xs)
    groups = []
    current = [line_xs[0]]

    for x in line_xs[1:]:
        if x - current[-1] <= 1:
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


def compute_base_spacing(medians):
    if len(medians) < 2:
        return None, []

    diffs = [medians[i+1] - medians[i] for i in range(len(medians)-1)]

    # we take the smallest 20% of the value
    k = max(1, len(diffs) // 5)
    smallest = sorted(diffs)[:k]

    base_spacing = int(np.mean(smallest))
    return base_spacing, diffs

def reconstruct_medians_with_missing_lines(img, medians, base_spacing, tolerance=3):
    """
        Reconstructs missing lines iteratively:
        cur → cur + base_spacing → cur + 2 * base_spacing → ... → nxt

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

        # If the spacing is normal → we add nothing
        if base_spacing - tolerance <= diff <= base_spacing + tolerance:
            new_medians.append(nxt)
            continue

        # If the gap is too large → we iteratively add the missing lines
        expected = cur + base_spacing

        while expected < nxt - tolerance:
            # We are looking for a line in the expected area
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

            expected += base_spacing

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