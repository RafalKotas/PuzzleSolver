"""
Spójne składowe (connected components) na obrazie binarnym.

Jedno miejsce zamiast ręcznego BFS kopiowanego w kilku plikach.
Biały piksel (255) = obiekt, czarny (0) = tło.
"""

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class Component:
    label: int   # numer składowej w macierzy `labels`
    x: int       # lewa krawędź bounding boxa
    y: int       # górna krawędź bounding boxa
    w: int       # szerokość
    h: int       # wysokość
    area: int    # liczba pikseli

    @property
    def x_max(self) -> int:
        return self.x + self.w - 1

    @property
    def y_max(self) -> int:
        return self.y + self.h - 1


def find_components(bin_img: np.ndarray, connectivity: int = 4) -> tuple[list[Component], np.ndarray]:
    """
    Zwraca (lista składowych, macierz labels).
    connectivity=4 – sąsiedzi tylko bokiem (tak jak dotychczasowy BFS).
    Składowe są w kolejności skanowania obrazu (wiersz po wierszu, od lewej).
    """
    mask = (bin_img == 255).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=connectivity)

    components = [
        Component(label=i, x=int(x), y=int(y), w=int(w), h=int(h), area=int(area))
        for i, (x, y, w, h, area) in enumerate(stats)
        if i != 0  # 0 = tło
    ]
    return components, labels


def component_pixels(labels: np.ndarray, comp: Component) -> list[tuple[int, int]]:
    """Lista pikseli składowej w formacie (y, x)."""
    ys, xs = np.nonzero(labels == comp.label)
    return list(zip(ys.tolist(), xs.tolist()))
