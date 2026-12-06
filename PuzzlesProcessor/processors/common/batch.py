"""
Universal batch runner – the same for every puzzle type.

For every file:
  1. calls the function assigned to the file's source (pazyl / logiMix / ...),
  2. adds the "source" field to the result,
  3. saves the result as JSON,
  4. returns the status: OK / WRONG (validation failed) / ERROR (exception).

Which files are processed is decided by a FileFilter
(processors/common/file_selection.py): source, year, month, puzzle number,
random sample, limit.
"""

import sys
import traceback
from dataclasses import dataclass

from processors.common.file_selection import FileFilter, PuzzleFile, describe_file, select_files
from processors.common.json_output import save_puzzle_json
from processors.common.puzzle_type import PuzzleType
from utils import list_all_puzzle_files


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
# Finding files
# --------------------------------------------------------------------------- #

def find_files(puzzle: PuzzleType, file_filter: FileFilter | None = None) -> list[PuzzleFile]:
    """All files of this puzzle type that pass the filter, in natural order."""
    paths = list_all_puzzle_files(puzzle.name, puzzle.data_dir, puzzle.sources)
    return select_files(paths, puzzle.sources, file_filter)


def detect_source(puzzle: PuzzleType, path: str) -> str:
    """Source of the file from the folder names in its path (works with / and \\)."""
    return describe_file(path, puzzle.sources).source


# --------------------------------------------------------------------------- #
# Processing
# --------------------------------------------------------------------------- #

def _is_valid(result) -> bool:
    """If the processor returns {"validation": {"valid": ...}}, use it.
    Otherwise the result is assumed to be valid."""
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


def run_batch(puzzle: PuzzleType, file_filter: FileFilter | None = None,
              verbose: bool = False, dry_run: bool = False) -> list[FileResult]:
    print(f"\n=== {puzzle.name.upper()} BATCH ===")

    files = find_files(puzzle, file_filter)
    print(f"Selected {len(files)} {puzzle.name} files ({(file_filter or FileFilter()).describe()}).")

    if dry_run:
        for f in files:
            print(f"  {f.path}")
        return []

    if puzzle.on_start:
        puzzle.on_start()

    results = []
    for i, f in enumerate(files, start=1):
        print(f"\n[{i}/{len(files)}] Processing: {f.path}")
        file_result = process_file(puzzle, f.source, f.path, verbose)
        print(f"Result: {file_result.status} {file_result.message}".rstrip())
        results.append(file_result)

    return results
