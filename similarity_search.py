from __future__ import annotations

import csv
import heapq
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from time import perf_counter
from typing import Iterable, Sequence

import editdistance
from jamorasep.main import Morasep


@dataclass(frozen=True)
class NounEntry:
    surface: str
    pronunciation: str
    noun_id: str
    mora: tuple[str, ...]


@dataclass(frozen=True)
class RankedResult:
    surface: str
    pronunciation: str
    noun_id: str
    distance: int
    jaccard: float


_MORA_PARSER = Morasep()


def _mora_sequence(text: str) -> tuple[str, ...]:
    normalized = (text or "").strip()
    if not normalized:
        return tuple()
    try:
        morae = _MORA_PARSER.parse(normalized)
    except Exception:
        # Fallback to character-level if Morasep fails
        morae = list(normalized)
    return tuple(morae)


def load_nouns(csv_path: str | Path) -> list[NounEntry]:
    """Load noun entries from nouns.csv."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"nouns CSV not found: {path}")

    entries: list[NounEntry] = []
    with path.open("r", encoding="utf-8", newline="") as csvfile:
        reader = csv.DictReader(csvfile)
        if reader.fieldnames is None:
            raise ValueError("nouns.csv must include a header row")

        for row in reader:
            surface = row.get("surface")
            pronunciation = (row.get("pronunciation", "") or "").strip()
            noun_id = row.get("id", "")
            if not surface:
                continue
            mora_source = pronunciation if pronunciation else surface
            mora = _mora_sequence(mora_source)
            entries.append(
                NounEntry(
                    surface=surface,
                    pronunciation=pronunciation,
                    noun_id=noun_id,
                    mora=mora,
                )
            )

    return entries


def _jaccard_similarity(lhs_chars: set[str], rhs_chars: set[str]) -> float:
    if not lhs_chars and not rhs_chars:
        return 1.0
    union = lhs_chars | rhs_chars
    if not union:
        return 0.0
    return len(lhs_chars & rhs_chars) / len(union)


def rank_by_edit_distance(
    target: str,
    entries: Sequence[NounEntry],
    *,
    top_n: int = 100,
) -> tuple[float, list[RankedResult]]:
    """Rank entire vocabulary purely by edit distance."""
    target_mora = _mora_sequence(target)
    ranked: list[RankedResult] = []
    start = perf_counter()

    for entry in entries:
        distance = int(editdistance.eval(target_mora, entry.mora))
        ranked.append(
            RankedResult(
                surface=entry.surface,
                pronunciation=entry.pronunciation,
                noun_id=entry.noun_id,
                distance=distance,
                jaccard=0.0,
            )
        )

    ranked.sort(key=lambda result: (result.distance, result.surface))
    elapsed = perf_counter() - start
    return elapsed, ranked[:top_n]


def rank_with_jaccard_prefilter(
    target: str,
    entries: Sequence[NounEntry],
    *,
    filter_size: int = 1000,
    top_n: int = 100,
) -> tuple[float, list[RankedResult], int]:
    """Use a Jaccard similarity filter before computing edit distance."""
    if filter_size <= 0:
        raise ValueError("filter_size must be positive")

    target_mora = _mora_sequence(target)
    target_mora_set = set(target_mora)
    heap: list[tuple[float, int, NounEntry]] = []
    tie_counter = count()
    start = perf_counter()

    for entry in entries:
        sim = _jaccard_similarity(target_mora_set, set(entry.mora))
        candidate = (sim, next(tie_counter), entry)
        if len(heap) < filter_size:
            heapq.heappush(heap, candidate)
            continue
        if candidate > heap[0]:
            heapq.heapreplace(heap, candidate)

    if not heap:
        return 0.0, [], 0

    ranked: list[RankedResult] = []
    for sim, _, entry in heap:
        distance = int(editdistance.eval(target_mora, entry.mora))
        ranked.append(
            RankedResult(
                surface=entry.surface,
                pronunciation=entry.pronunciation,
                noun_id=entry.noun_id,
                distance=distance,
                jaccard=sim,
            )
        )

    ranked.sort(key=lambda result: (result.distance, result.surface))
    elapsed = perf_counter() - start
    return elapsed, ranked[:top_n], len(heap)


def format_results(results: Iterable[RankedResult], limit: int) -> list[str]:
    lines: list[str] = []
    for rank, result in enumerate(results, start=1):
        lines.append(
            f"{rank:>3}. dist={result.distance:<2} jaccard={result.jaccard:0.3f} "
            f"surface={result.surface} pronunciation={result.pronunciation} id={result.noun_id}"
        )
        if rank >= limit:
            break
    return lines
