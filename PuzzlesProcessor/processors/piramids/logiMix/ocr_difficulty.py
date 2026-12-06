def filter_star_components_unified(rot_components,
                                   filename_components,
                                   digit_groups,
                                   white_frame_rot,
                                   min_size=100,
                                   max_size=160):
    """
    Unified star detection:
    - excludes filename components (including 'p')
    - excludes digit groups (top/bottom/left/right)
    - keeps only components inside the grid
    - filters by size
    """

    x_min = white_frame_rot["x_min"]
    x_max = white_frame_rot["x_max"]
    y_min = white_frame_rot["y_min"]
    y_max = white_frame_rot["y_max"]

    # flatten digit groups
    digit_group_flat = []
    for group in digit_groups.values():
        for comp in group:
            if comp is not None:
                digit_group_flat.append(comp)

    # centers of filename components for fast exclusion
    filename_centers = {comp["center"] for comp in filename_components}

    stars = []

    for comp in rot_components:
        cx, cy = comp["center"]
        x, y, w, h = comp["bbox"]

        # skip filename components
        if (cx, cy) in filename_centers:
            continue

        # skip digit groups
        if comp in digit_group_flat:
            continue

        # must be outside grid
        if x_min < cx < x_max and y_min < cy < y_max:
            continue

        # size filter
        if w < min_size or h < min_size:
            continue
        if w > max_size or h > max_size:
            continue

        stars.append(comp)

    return stars
