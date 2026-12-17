import os
import cv2

from processors.common.logiMix.path_parser import parse_logi_mix_path
from processors.common.logiMix.common_preprocessing import (
    binarize_logi_mix,
    clean_binary_image,
    find_white_frame,
    find_small_black_background_pixels,
    find_black_components_on_mask,
    compute_angle_from_filename_bbox_center,
    compute_angle_from_grid_edges,
    rotate_image
)
from processors.common.logiMix.debug import (
    debug_frame_bbox,
    debug_small_black_mask,
    debug_white_components_on_original,
    debug_filename_group,
    debug_filename_bboxes,
    debug_angle_line,
    debug_filename_digits
)
from processors.common.logiMix.ocr_filename import (
    find_filename_group,
    sort_filename_digits,
    extract_full_filename_crop,
    save_individual_filename_digits
)

# clean_filename_group: a character lower than the text line by more than this part of the
# typical character height, or lower than this part of it, is not a filename character.
FILENAME_MAX_CENTRE_SHIFT = 0.5
FILENAME_MIN_HEIGHT = 0.5
# ... and a component with less ink than this part of the typical character area is a speck
# (2026/12/24_2: speck 94 px vs characters 553-607 px; a "1" has ~0.5 of a typical area).
FILENAME_MIN_AREA = 0.3


def debug_grid_edges(bin_img, details, angle, path):
    """
    Debug image of compute_angle_from_grid_edges: the points of each edge that lie on its
    line (red / green / blue / yellow for top / bottom / left / right), the fitted lines
    (white) and the angles in the top-left corner.
    """
    img = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR) // 3
    h, w = bin_img.shape
    colours = {"top": (0, 0, 255), "bottom": (0, 255, 0), "left": (255, 0, 0), "right": (0, 255, 255)}
    for side, colour in colours.items():
        if side not in details:
            continue
        slope, offset, pos, val = details[side]
        horizontal = side in ("top", "bottom")
        for p, v in zip(pos, val):
            x, y = (p, v) if horizontal else (v, p)
            cv2.circle(img, (int(x), int(y)), 2, colour, -1)
        end = w - 1 if horizontal else h - 1
        a, b = (0, offset), (end, slope * end + offset)
        if not horizontal:
            a, b = (a[1], a[0]), (b[1], b[0])
        cv2.line(img, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), (255, 255, 255), 1)
    text = "grid angle: " + ("none" if angle is None else f"{angle:.2f}") + "  edges: " + \
           ", ".join(f"{a:.2f}" for a in details.get("angles", []))
    cv2.putText(img, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    cv2.imwrite(path, img)


def clean_filename_group(components, expected_count=6, max_shift=FILENAME_MAX_CENTRE_SHIFT,
                         min_height=FILENAME_MIN_HEIGHT, min_area=FILENAME_MIN_AREA):
    """
    Removes components that are not filename characters from the group found by
    find_filename_group (e.g. a speck just below-left of the "a", or under the last digit):
      - too small: height < min_height · median height of the group,
      - too little ink: area < min_area · median area of the group,
      - off the text line: centre more than max_shift · median height above / below
        the median centre of the group,
    and if there are still more than expected_count, keeps the expected_count
    rightmost ones (the ID ends at its right edge).
    The "a" is lower than the digits, but only by ~1/4 of their height, so it stays.
    """
    if len(components) <= 1:
        return list(components)
    heights = sorted(c["bbox"][3] for c in components)
    areas = sorted(c["area"] for c in components)
    centres = sorted(c["bbox"][1] + c["bbox"][3] / 2 for c in components)
    med_h = heights[len(heights) // 2]
    med_area = areas[len(areas) // 2]
    med_cy = centres[len(centres) // 2]
    kept = [c for c in components
            if c["bbox"][3] >= min_height * med_h
            and c["area"] >= min_area * med_area
            and abs(c["bbox"][1] + c["bbox"][3] / 2 - med_cy) <= max_shift * med_h]
    if len(kept) > expected_count:
        kept = sorted(kept, key=lambda c: c["bbox"][0])[-expected_count:]
    return kept


def run_logi_mix_pre_pipeline(path, puzzle_type, debug=True, pad_rotation=False, clean_filename=False,
                              angle_source="filename"):
    """
    angle_source="grid": the rotation angle is taken from the outer edges of the grid
    (compute_angle_from_grid_edges); when they cannot be fitted, from the filename as before.
    "filename" keeps the old behaviour (angle from the first and last filename digit).
    clean_filename=True: clean_filename_group removes specks / components off the text
    line from the filename group (before the angle is computed and after the rotation).
    pad_rotation=True: rotate on an extended canvas (rotate_image(pad=True)), so the filename
    and other content near the scan border is not cut off; all later coordinates refer to the
    larger rotated image. False keeps the old behaviour for the puzzles that were not re-checked.
    """
    # Parse path
    year, month, puzzle_id = parse_logi_mix_path(path)
    img = cv2.imread(path)
    base = os.path.splitext(os.path.basename(path))[0]
    output_dir = os.path.join("output", puzzle_type, "logiMix", year, month, puzzle_id)
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: Convert the puzzle image to a clean binary (black/white) format.
    # This simplifies all later processing and ensures consistent component detection.
    bin_img = binarize_logi_mix(img)
    if debug:
        cv2.imwrite(output_dir + "/step1_binary.png", bin_img)

    # Step 2: Remove small noise artifacts from the binary image.
    # Produces a stable, noise‑free base for frame and background detection.
    bin_img_cleaned = clean_binary_image(bin_img)
    if debug:
        cv2.imwrite(output_dir + "/step2_clean.png", bin_img_cleaned)

    # Step 3: Locate the large white rectangular frame surrounding the puzzle grid.
    # This frame defines the puzzle boundary and helps isolate background pixels.
    white_frame = find_white_frame(bin_img_cleaned)
    if debug:
        debug_frame_bbox(bin_img_cleaned, white_frame, output_dir + "/step3_white_frame.png")

    # Step 4: Identify tiny black pixels inside the white frame.
    # These pixels are used to detect background components such as filename digits.
    small_black_mask = find_small_black_background_pixels(bin_img_cleaned, white_frame)
    if debug:
        debug_small_black_mask(bin_img_cleaned, small_black_mask, output_dir + "/step4_small_black_mask.png")
    mask_raw = small_black_mask * 255

    # Step 5: Extract connected white components located on the black background mask.
    # These components include filename digits, stars, and other metadata elements.
    components = find_black_components_on_mask(mask_raw)
    if debug:
        debug_white_components_on_original(
            bin_img_cleaned,
            components,
            os.path.join(output_dir, "step5_background_components.png")
        )

    # Step 6–7: Group background components into the filename cluster (e.g., "x00001").
    # Debug bounding boxes to verify correct grouping.
    filename_components = find_filename_group(components, max_dist=50, expected_count=6)
    if clean_filename:
        filename_components = clean_filename_group(filename_components, expected_count=6)
    if debug:
        debug_filename_group(bin_img_cleaned, filename_components, output_dir + "/step6_filename_group.png")

    if debug:
        debug_filename_bboxes(
            bin_img_cleaned,
            filename_components,
            os.path.join(output_dir, "step7_filename_bboxes.png")
        )

    # Step 8: Compute the rotation angle of the puzzle.
    # angle_source="grid": from the outer edges of the grid; the filename angle (the line between
    # the first and last filename digit) only when the edges cannot be fitted.
    angle_deg = None
    used_angle_source = "filename"
    if angle_source == "grid":
        details = {}
        angle_deg = compute_angle_from_grid_edges(bin_img_cleaned, details)
        if debug:
            debug_grid_edges(bin_img_cleaned, details, angle_deg, output_dir + "/step8_grid_edges.png")
        if angle_deg is not None:
            used_angle_source = "grid"
    if angle_deg is None:
        angle_deg = compute_angle_from_filename_bbox_center(filename_components)
        if debug:
            debug_angle_line(bin_img_cleaned, filename_components, angle_deg, output_dir + "/step8_angle_line.png")

    # Step 9: Rotate the binary image by the computed angle.
    # Produces a perfectly horizontal puzzle grid for further processing.
    rotated_bin_img_cleaned = rotate_image(bin_img_cleaned, angle_deg, pad=pad_rotation)
    cv2.imwrite(output_dir + "/STEP_9_rotated.png", rotated_bin_img_cleaned)

    # Steps 10–12: Repeat background detection on the rotated image.
    # Re-extract filename digits, sort them, crop them, and perform OCR to obtain the filename.
    white_frame_rot = find_white_frame(rotated_bin_img_cleaned)
    rot_small_black_mask = find_small_black_background_pixels(rotated_bin_img_cleaned, white_frame_rot)
    if debug:
        debug_frame_bbox(rotated_bin_img_cleaned, white_frame_rot, output_dir + "/step10_white_frame_rot.png")

    if debug:
        debug_small_black_mask(rotated_bin_img_cleaned, rot_small_black_mask, output_dir + "/step11_rot_small_black_mask.png")

    rot_mask_raw = rot_small_black_mask * 255
    rot_components = find_black_components_on_mask(rot_mask_raw)

    if debug:
        debug_white_components_on_original(
            rotated_bin_img_cleaned,
            rot_components,
            os.path.join(output_dir, "step12_rot_background_components.png")
        )

    rot_filename_components = find_filename_group(rot_components, max_dist=50, expected_count=6)
    if clean_filename:
        rot_filename_components = clean_filename_group(rot_filename_components, expected_count=6)
    digits_sorted = sort_filename_digits(rot_filename_components)
    debug_filename_digits(rotated_bin_img_cleaned, digits_sorted, os.path.join(output_dir, "STEP_13_rotated_filename_digits.png"))
    extract_full_filename_crop(rotated_bin_img_cleaned, digits_sorted, output_dir)
    save_individual_filename_digits(rotated_bin_img_cleaned, digits_sorted, output_dir)

    return {
        "output_dir": output_dir,
        "rotated_bin_img_cleaned": rotated_bin_img_cleaned,
        "white_frame_rot": white_frame_rot,
        "rot_components": rot_components,
        "rot_filename_components": rot_filename_components,
        "digits_sorted": digits_sorted,
        "angle": angle_deg,
        "angle_source": used_angle_source,
        "base": base,
        "year": year,
        "month": month,
        "puzzle_id": puzzle_id
    }
