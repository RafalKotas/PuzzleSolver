import cv2

def debug_frame_bbox(bin_img, frame_bbox, out_path):
    """
    Draw the detected puzzle frame bounding box on the binary image.
    Used to verify correct frame detection (Step 3).
    """

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    x_min = frame_bbox["x_min"]
    x_max = frame_bbox["x_max"]
    y_min = frame_bbox["y_min"]
    y_max = frame_bbox["y_max"]

    # Draw the frame bounding box (green).
    cv2.rectangle(
        dbg,
        (x_min, y_min),
        (x_max, y_max),
        (0, 255, 0),  # BGR
        3
    )

    cv2.imwrite(out_path, dbg)

def debug_small_black_mask(bin_img, mask, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    dbg[mask == 1] = (0, 255, 0)  # green pixels (BGR)

    cv2.imwrite(out_path, dbg)

def debug_white_components_on_original(bin_img, components, out_path):
    """
    Highlight detected white components (from the background mask)
    directly on the original binary image.
    Useful for visualizing filename/stars/background elements.
    """

    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for comp in components:
        mask = comp["mask"]
        dbg[mask == 1] = (255, 255, 0)  # cyan

    cv2.imwrite(out_path, dbg)

def debug_filename_group(bin_img, filename_components, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for comp in filename_components:
        mask = comp["mask"]
        dbg[mask == 1] = (0, 255, 255)  # cyan

    cv2.imwrite(out_path, dbg)

def debug_filename_bboxes(bin_img, filename_components, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    for comp in filename_components:
        x, y, w, h = comp["bbox"]
        cv2.rectangle(dbg, (x, y), (x + w, y + h), (0, 255, 255), 2)  # cyan

    cv2.imwrite(out_path, dbg)

def debug_angle_line(bin_img, filename_components, angle_deg, out_path):
    dbg = cv2.cvtColor(bin_img, cv2.COLOR_GRAY2BGR)

    comps = sorted(filename_components, key=lambda c: c["center"][0])

    x1, y1 = comps[1]["center"]
    x2, y2 = comps[-1]["center"]

    cv2.line(dbg, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(dbg, f"{angle_deg:.2f} deg", (x1, y1 - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imwrite(out_path, dbg)

def debug_filename_digits(img, digits, out_path):
    dbg = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if len(img.shape) == 2 else img.copy()

    for d in digits:
        x, y, w, h = d["bbox"]
        cv2.rectangle(dbg, (x, y), (x + w, y + h), (0, 255, 255), 2)

    cv2.imwrite(out_path, dbg)