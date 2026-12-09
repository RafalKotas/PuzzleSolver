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

def run_logi_mix_pre_pipeline(path, puzzle_type, debug=True, pad_rotation=False):
    """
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
    if debug:
        debug_filename_group(bin_img_cleaned, filename_components, output_dir + "/step6_filename_group.png")

    if debug:
        debug_filename_bboxes(
            bin_img_cleaned,
            filename_components,
            os.path.join(output_dir, "step7_filename_bboxes.png")
        )

    # Step 8: Compute the rotation angle of the puzzle using the filename digit alignment.
    # The angle is derived from the line between the first and last filename digit.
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
        "base": base,
        "year": year,
        "month": month,
        "puzzle_id": puzzle_id
    }
