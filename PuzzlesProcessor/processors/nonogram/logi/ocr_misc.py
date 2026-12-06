from processors.common.components import find_components


def detect_difficulty_from_stars(stars_img,
                                 min_size=80,
                                 max_size=155):
    """
        stars_img – binary image stars_area.png
        Returns the difficulty as a float (np. 1.0, 2.0, 3.0)
        = number of components with width and height in [min_size, max_size].
    """
    components, _ = find_components(stars_img)

    star_count = sum(
        1 for c in components
        if min_size <= c.w <= max_size and min_size <= c.h <= max_size
    )
    return float(star_count)
