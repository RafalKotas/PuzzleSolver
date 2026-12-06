"""
Uniwersalny runner wsadowy – ten sam dla każdego typu zagadki.

Dla każdego pliku:
  1. wywołuje funkcję przypisaną do źródła (pazyl / logiMix / ...),
  2. dopisuje do wyniku pole "source",
  3. zapisuje wynik do JSON,
  4. zwraca status: OK / WRONG (walidacja nie przeszła) / ERROR (wyjątek).
"""

import sys
import traceback
from dataclasses import dataclass
from pathlib import Path

from processors.common.json_output import save_puzzle_json
from processors.common.puzzle_type import PuzzleType
from processors.common.utils import list_all_puzzle_files


@dataclass
class FileResult:
    puzzle: str
    source: str
    path: str
    status: str        # "OK" | "WRONG" | "ERROR"
    message: str = ""

    def __str__(self) -> str:
        line = f"[{self.puzzle}/{self.source}] {self.path} - {self.status}"
        return f"{line} ({self.message})" if self.message else line


# --------------------------------------------------------------------------- #
# Wyszukiwanie plików
# --------------------------------------------------------------------------- #

def find_files(puzzle: PuzzleType, limit: int | None = None) -> list[tuple[str, str]]:
    """Zwraca listę par (źródło, ścieżka). Źródło jest znane z góry –
    nie trzeba go wycinać ze ścieżki."""
    files = []
    for source in puzzle.sources:
        for path in list_all_puzzle_files(puzzle.name, puzzle.data_dir, [source]):
            files.append((source, path))
    return files[:limit] if limit else files


def detect_source(puzzle: PuzzleType, path: str) -> str:
    """Ustala źródło pojedynczego pliku na podstawie nazw katalogów w ścieżce."""
    parts = Path(path).parts
    for source in puzzle.sources:
        if source in parts:
            return source
    raise ValueError(
        f"Nie rozpoznano źródła w ścieżce {path!r}. "
        f"Dostępne źródła dla {puzzle.name}: {puzzle.sources}"
    )


# --------------------------------------------------------------------------- #
# Przetwarzanie
# --------------------------------------------------------------------------- #

def _is_valid(result) -> bool:
    """Jeśli procesor zwraca {"validation": {"valid": ...}}, bierzemy to pod uwagę.
    W przeciwnym razie zakładamy, że wynik jest poprawny."""
    validation = result.get("validation") if isinstance(result, dict) else None
    if isinstance(validation, dict) and "valid" in validation:
        return bool(validation["valid"])
    return True


def process_file(puzzle: PuzzleType, source: str, path: str, verbose: bool = False) -> FileResult:
    handler = puzzle.handlers[source]
    try:
        result = handler(path)
        if isinstance(result, dict):
            result.setdefault("source", source)
        save_puzzle_json(result, puzzle.name)
    except Exception as e:
        if verbose:
            traceback.print_exc(file=sys.stdout)
        return FileResult(puzzle.name, source, path, "ERROR", f"{type(e).__name__}: {e}")

    status = "OK" if _is_valid(result) else "WRONG"
    return FileResult(puzzle.name, source, path, status)


def run_batch(puzzle: PuzzleType, limit: int | None = None, verbose: bool = False) -> list[FileResult]:
    print(f"\n=== {puzzle.name.upper()} BATCH ===")

    files = find_files(puzzle, limit)
    print(f"Found {len(files)} {puzzle.name} files.")

    if puzzle.on_start:
        puzzle.on_start()

    results = []
    for source, path in files:
        print(f"\nProcessing: {path}")
        file_result = process_file(puzzle, source, path, verbose)
        print(f"Result: {file_result.status} {file_result.message}".rstrip())
        results.append(file_result)

    return results
