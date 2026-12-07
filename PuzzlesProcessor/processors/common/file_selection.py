"""
Choosing which puzzle files to process: filters (source, year, month, puzzle number),
a limit and a random sample.

Shared by batch_runner.py and the tools in tools/, so every tool understands the
same options:

    --source logi logiMix     only these sources
    --year 2023 2024          only these years
    --month 10 11             only these months (10 and "10", 7 and "07" are the same)
    --puzzle 5 18_19          only these puzzle numbers (file name without .png)
    --sample 200 [--seed 1]   200 files chosen at random (the same ones for the same seed)
    --limit 200               the first 200 files (after the other filters)

Files are ordered naturally: source -> year -> month -> puzzle number
(2 before 10, "3_1" before "3_2" before "4").

Paths look like  <data_dir>/<source>/<year>/<month>/<puzzle_no>.png
(e.g. data/nonogram/logi/2023/10/13.png). Year / month are read from the folders
right after the source; for paths without them (e.g. data/nonogram/pazyl/12.png)
they are None, and such files are skipped when --year / --month is given.
"""

import random
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PuzzleFile:
    path: str
    source: str
    year: str | None
    month: str | None
    puzzle_no: str

    @property
    def tag(self) -> str:
        """logi/2023/10/13 – short readable name."""
        return "/".join(p for p in (self.source, self.year, self.month, self.puzzle_no) if p)


def _numbers(text: str | None) -> tuple:
    """'3_1' -> (3, 1); '07' -> (7,); text without digits goes last."""
    nums = tuple(int(n) for n in re.findall(r"\d+", text or ""))
    return nums if nums else (10 ** 9,)


def _norm_number(text) -> str:
    """'07' -> '7', '2023' -> '2023'; non-numbers stay as they are."""
    text = str(text).strip()
    return str(int(text)) if text.isdigit() else text


def describe_file(path: str, sources: list[str]) -> PuzzleFile:
    """Reads source / year / month / puzzle number from the path."""
    parts = path.replace("\\", "/").split("/")
    src_idx = next((i for i, p in enumerate(parts) if p in sources), None)
    if src_idx is None:
        raise ValueError(f"No source {sources} in path {path!r}")

    folders = parts[src_idx + 1:-1]
    year = folders[0] if len(folders) >= 1 and re.fullmatch(r"\d{4}", folders[0]) else None
    month = folders[1] if year and len(folders) >= 2 and re.fullmatch(r"\d{1,2}", folders[1]) else None
    puzzle_no = parts[-1].rsplit(".", 1)[0]
    return PuzzleFile(path, parts[src_idx], year, month, puzzle_no)


def sort_key(f: PuzzleFile, sources: list[str]):
    source_rank = sources.index(f.source) if f.source in sources else len(sources)
    return source_rank, _numbers(f.year), _numbers(f.month), _numbers(f.puzzle_no), f.puzzle_no


@dataclass
class FileFilter:
    sources: list[str] | None = None
    years: list[str] | None = None
    months: list[str] | None = None
    puzzle_nos: list[str] | None = None
    sample: int | None = None
    seed: int = 0
    limit: int | None = None

    def is_empty(self) -> bool:
        return not any((self.sources, self.years, self.months, self.puzzle_nos, self.sample, self.limit))

    def matches(self, f: PuzzleFile) -> bool:
        if self.sources and f.source not in self.sources:
            return False
        if self.years and (f.year is None or _norm_number(f.year) not in map(_norm_number, self.years)):
            return False
        if self.months and (f.month is None or _norm_number(f.month) not in map(_norm_number, self.months)):
            return False
        if self.puzzle_nos and f.puzzle_no not in self.puzzle_nos:
            return False
        return True

    def apply(self, files: list[PuzzleFile], sources: list[str]) -> list[PuzzleFile]:
        """Filters, then takes the random sample, then the limit. Result is naturally sorted."""
        chosen = sorted((f for f in files if self.matches(f)), key=lambda f: sort_key(f, sources))
        if self.sample and self.sample < len(chosen):
            chosen = random.Random(self.seed).sample(chosen, self.sample)
            chosen.sort(key=lambda f: sort_key(f, sources))
        if self.limit:
            chosen = chosen[:self.limit]
        return chosen

    def describe(self) -> str:
        parts = []
        for name, value in (("source", self.sources), ("year", self.years),
                            ("month", self.months), ("puzzle", self.puzzle_nos)):
            if value:
                parts.append(f"{name}={','.join(value)}")
        if self.sample:
            parts.append(f"sample={self.sample} (seed {self.seed})")
        if self.limit:
            parts.append(f"limit={self.limit}")
        return ", ".join(parts) or "all files"


def add_filter_arguments(parser) -> None:
    """Adds the common filter options to an argparse parser."""
    group = parser.add_argument_group("file selection")
    group.add_argument("--source", nargs="+", metavar="SRC", help="only these sources, e.g. logi logiMix")
    group.add_argument("--year", nargs="+", metavar="YYYY", help="only these years, e.g. 2023 2024")
    group.add_argument("--month", nargs="+", metavar="M", help="only these months, e.g. 10 11")
    group.add_argument("--puzzle", nargs="+", metavar="NO", help="only these puzzle numbers, e.g. 5 18_19")
    group.add_argument("--sample", type=int, metavar="N", help="N files chosen at random (repeatable with --seed)")
    group.add_argument("--seed", type=int, default=0, help="seed for --sample (default 0)")
    group.add_argument("--limit", type=int, metavar="N", help="at most N files (after the other filters)")


def filter_from_args(args) -> FileFilter:
    return FileFilter(sources=args.source, years=args.year, months=args.month, puzzle_nos=args.puzzle,
                      sample=args.sample, seed=args.seed, limit=args.limit)


def select_files(paths: list[str], sources: list[str], file_filter: FileFilter | None = None) -> list[PuzzleFile]:
    """Paths -> described, filtered and sorted PuzzleFile list."""
    files = [describe_file(p, sources) for p in paths]
    return (file_filter or FileFilter()).apply(files, sources)
