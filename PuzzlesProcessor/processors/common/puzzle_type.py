"""
Opis jednego typu zagadki: gdzie leżą pliki i czym przetworzyć każde źródło.

Każdy folder w processors/<typ_zagadki>/ ma plik puzzle.py, który tworzy
jeden obiekt PuzzleType. Runner (processors/common/batch.py) nie wie nic
o konkretnych zagadkach – korzysta tylko z tego opisu.
"""

from dataclasses import dataclass
from typing import Any, Callable

# Funkcja przetwarzająca jeden plik: ścieżka -> wynik (słownik zapisywany do JSON).
Handler = Callable[[str], dict[str, Any]]


@dataclass(frozen=True)
class PuzzleType:
    # Nazwa typu, np. "slitherlink". Używana do szukania plików i jako nazwa w JSON.
    name: str

    # Katalog z danymi, np. "data/slitherlink". Podkatalogi to źródła (pazyl, logiMix, ...).
    data_dir: str

    # Źródło -> funkcja przetwarzająca plik z tego źródła.
    handlers: dict[str, Handler]

    # Opcjonalnie: wywoływane raz przed batchem (np. wypisanie nagłówka tabeli).
    on_start: Callable[[], None] | None = None

    @property
    def sources(self) -> list[str]:
        return list(self.handlers)
