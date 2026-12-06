def filter_star_components(components, filename_components, min_w=25, min_h=25):
    """
    Return components that are NOT part of filename and match star size constraints.
    """

    # centers of filename components for fast exclusion
    filename_centers = {comp["center"] for comp in filename_components}

    stars = []

    for comp in components:
        cx, cy = comp["center"]
        x, y, w, h = comp["bbox"]

        # skip filename components
        if (cx, cy) in filename_centers:
            continue

        # star size filter
        if (h > 100 and w > min_w) or (w > 100 and h > min_h):
            stars.append(comp)

    return stars