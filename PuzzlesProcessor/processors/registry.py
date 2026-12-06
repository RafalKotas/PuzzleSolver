"""
Lista wszystkich obsługiwanych typów zagadek.

Dodanie nowego typu:
  1. utwórz processors/<typ>/<źródło>/pipeline.py z funkcją przetwarzającą plik,
  2. utwórz processors/<typ>/puzzle.py z obiektem PUZZLE = PuzzleType(...),
  3. dopisz go poniżej.
"""

from processors.akari.puzzle import PUZZLE as AKARI
from processors.architect.puzzle import PUZZLE as ARCHITECT
from processors.hitori.puzzle import PUZZLE as HITORI
from processors.nonogram.puzzle import PUZZLE as NONOGRAM
from processors.piramids.puzzle import PUZZLE as PIRAMIDS
from processors.slitherlink.puzzle import PUZZLE as SLITHERLINK
from processors.sudoku_type.sudoku.puzzle import PUZZLE as SUDOKU

PUZZLE_TYPES = {
    puzzle.name: puzzle
    for puzzle in (
        NONOGRAM,
        SLITHERLINK,
        ARCHITECT,
        SUDOKU,
        PIRAMIDS,
        AKARI,
        HITORI,
    )
}
