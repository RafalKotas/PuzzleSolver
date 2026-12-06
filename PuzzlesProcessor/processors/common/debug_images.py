"""
Zapis obrazów pośrednich (debug) – w jednym miejscu.

Zamiast przekazywać output_dir do każdej funkcji i zapisywać obrazy zawsze,
przekazujemy obiekt DebugImages. Gdy enabled=False, save() nic nie robi,
a kod rysujący obrazy debug może sprawdzić `images.enabled` i w ogóle ich nie liczyć.
"""

import os

import cv2


class DebugImages:
    def __init__(self, output_dir: str, enabled: bool):
        self.output_dir = output_dir
        self.enabled = enabled

    def save(self, relative_path: str, img) -> None:
        """Zapisuje obraz w output_dir/relative_path (tylko gdy enabled)."""
        if not self.enabled:
            return
        path = os.path.join(self.output_dir, relative_path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        cv2.imwrite(path, img)
