from dataclasses import dataclass

from processors.common.components import find_components

# Components smaller / bigger than this in either direction are never part of a star:
# specks and thin lines (< NOISE_MIN) or grid / clue lines (> NOISE_MAX).
NOISE_MIN = 10
NOISE_MAX = 200

# A star (whole, or merged from its pieces) has width and height in this range.
STAR_MIN = 80
STAR_MAX = 170

# Pieces of one broken star do not always overlap – sometimes they only lie close to
# each other. Boxes closer than MERGE_GAP px (in both directions) are merged too.
# Clue digits are at least ~40 px apart, so they are not merged with each other;
# whole stars are never merged together (the merged box would be > STAR_MAX).
MERGE_GAP = 10

# A star is almost as high as wide: shorter side / longer side >= STAR_MIN_ASPECT.
# Whole stars: about 0.87–0.92 (110×97, 153×134, 159×139); a star merged from pieces can be
# a bit wider than a whole one (~0.80). Things of a star's size that are not stars are
# narrower: hand-drawn digits 82×126 (0.65), 100×143 (0.70), a clue "1" merged with
# a broken grid line 121×166 (0.73). 0.77 lies between the two groups.
STAR_MIN_ASPECT = 0.77


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    x_max: int
    y_max: int
    pieces: int = 1        # how many components were merged into this box

    @property
    def w(self) -> int:
        return self.x_max - self.x + 1

    @property
    def h(self) -> int:
        return self.y_max - self.y + 1

    def overlaps(self, other: "Box", gap: int = 0) -> bool:
        """
            True if the two boxes share at least one pixel, or – with gap > 0 – if
            they are at most `gap` px apart horizontally AND vertically.
        """
        return (self.x <= other.x_max + gap and other.x <= self.x_max + gap and
                self.y <= other.y_max + gap and other.y <= self.y_max + gap)

    def merged(self, other: "Box") -> "Box":
        return Box(min(self.x, other.x), min(self.y, other.y),
                   max(self.x_max, other.x_max), max(self.y_max, other.y_max),
                   self.pieces + other.pieces)


def merge_overlapping(boxes: list[Box], max_size: int = STAR_MAX, gap: int = MERGE_GAP) -> list[Box]:
    """
        Merges overlapping boxes (or boxes at most `gap` px apart) into one box,
        again and again until nothing changes.
        A star printed with a break falls apart into pieces whose boxes overlap;
        merging them gives back the box of the whole star.

        Two boxes are merged only if the result still fits one star (<= max_size in
        both directions) – so two neighbouring stars whose boxes happen to touch are
        not glued together.
    """
    boxes = list(boxes)
    changed = True
    while changed:
        changed = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                if not boxes[i].overlaps(boxes[j], gap):
                    continue
                m = boxes[i].merged(boxes[j])
                if m.w > max_size or m.h > max_size:
                    continue
                boxes[i] = m
                del boxes[j]
                changed = True
                break
            if changed:
                break
    return boxes


def is_star(box: Box, star_min=STAR_MIN, star_max=STAR_MAX, min_aspect=STAR_MIN_ASPECT) -> bool:
    """A star's size in both directions and an almost square shape."""
    if not (star_min <= box.w <= star_max and star_min <= box.h <= star_max):
        return False
    return min(box.w, box.h) / max(box.w, box.h) >= min_aspect


def find_star_boxes(stars_img,
                    noise_min=NOISE_MIN, noise_max=NOISE_MAX,
                    star_min=STAR_MIN, star_max=STAR_MAX, min_aspect=STAR_MIN_ASPECT,
                    merge_gap=MERGE_GAP):
    """
        stars_img – binary image of the stars area (ink = 255).

        1. Connected components; drop the ones that cannot be (a part of) a star:
           width or height < noise_min (specks, thin lines) or > noise_max (grid lines).
        2. Merge overlapping or nearly touching boxes (<= merge_gap px apart) –
           pieces of one broken star.
        3. A box with width and height in [star_min, star_max] and
           shorter side / longer side >= min_aspect is a star.

        Returns (stars, rejected, dropped):
            stars    – boxes counted as stars,
            rejected – boxes left after merging that do not have a star's size,
            dropped  – components removed as noise in step 1.
    """
    components, _ = find_components(stars_img)
    kept, dropped = [], []
    for c in components:
        box = Box(c.x, c.y, c.x_max, c.y_max)
        if min(c.w, c.h) < noise_min or max(c.w, c.h) > noise_max:
            dropped.append(box)
        else:
            kept.append(box)

    merged = merge_overlapping(kept, max_size=star_max, gap=merge_gap)
    stars = [b for b in merged if is_star(b, star_min, star_max, min_aspect)]
    rejected = [b for b in merged if not is_star(b, star_min, star_max, min_aspect)]
    return stars, rejected, dropped


def detect_difficulty_from_stars(stars_img):
    """
        stars_img – binary image of the stars area.
        Returns the difficulty as a float (e.g. 1.0, 2.0, 3.0) = number of stars
        found by find_star_boxes.
    """
    stars, _, _ = find_star_boxes(stars_img)
    return float(len(stars))