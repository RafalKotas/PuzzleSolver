def group_digits_around_grid(components, white_frame_rot):
    """
    Groups digit components into 4 directional groups around the puzzle grid.
    components: list of dicts: { "label": str, "bbox": (x,y,w,h), "centroid": (cx,cy) }
    white_frame_rot: dict with keys: x_min, x_max, y_min, y_max
    """

    x_min = white_frame_rot["x_min"]
    x_max = white_frame_rot["x_max"]
    y_min = white_frame_rot["y_min"]
    y_max = white_frame_rot["y_max"]

    groups = {
        "visible_from_top": [],
        "visible_from_bottom": [],
        "visible_from_left": [],
        "visible_from_right": []
    }

    for comp in components:
        if comp["area"] < 2000:
            continue

        cx, cy = comp["center"]

        # TOP: digit above grid
        if x_min < cx < x_max and cy < y_min:
            groups["visible_from_top"].append(comp)
            continue

        # BOTTOM: digit below grid
        if x_min < cx < x_max and cy > y_max:
            groups["visible_from_bottom"].append(comp)
            continue

        # LEFT: digit left of grid
        if cx < x_min and y_min < cy < y_max:
            groups["visible_from_left"].append(comp)
            continue

        # RIGHT: digit right of grid
        if cx > x_max and y_min < cy < y_max:
            groups["visible_from_right"].append(comp)
            continue

    return groups
