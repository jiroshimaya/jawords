from __future__ import annotations

import csv
import heapq
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from time import perf_counter
from typing import Iterable, Sequence

from kanasim import create_kana_distance_calculator, extend_long_vowel_moras
from jamorasep.main import Morasep


@dataclass(frozen=True)
class NounEntry:
    surface: str
    pronunciation: str
    noun_id: str


@dataclass(frozen=True)
class RankedResult:
    surface: str
    pronunciation: str
    noun_id: str
    distance: float


_MORA_PARSER = Morasep()


def _merge_long_vowels(morae: Iterable[str]) -> tuple[str, ...]:
    merged: list[str] = []
    for mora in morae:
        if mora == "ー" and merged:
            merged[-1] += mora
        else:
            merged.append(mora)
    return tuple(merged)


def _normalize_extended_morae(morae: Iterable[str]) -> list[str]:
    normalized: list[str] = []
    for mora in morae:
        if mora and mora[0] in {"ン", "ッ"} and mora.endswith("ー"):
            normalized.append(mora[0])
        else:
            normalized.append(mora)
    return normalized


def _mora_sequence(text: str) -> tuple[str, ...]:
    normalized = (text or "").strip()
    if not normalized:
        return tuple()
    return tuple(_normalize_extended_morae(extend_long_vowel_moras(normalized)))


def _normalize_pronunciation(text: str) -> str:
    return (text or "").strip()


def _entry_pronunciation(entry: NounEntry) -> str:
    pronunciation = entry.pronunciation if entry.pronunciation else entry.surface
    return _normalize_pronunciation(pronunciation)


def _calculator_preprocess(text: str) -> list[str]:
    return list(_mora_sequence(text))


_KANA_DISTANCE_CALCULATOR = create_kana_distance_calculator(
    preprocess_func=_calculator_preprocess,
    distance_type = "hamming"
)


def _kana_distance(lhs_text: str, rhs_text: str) -> float:
    lhs = _normalize_pronunciation(lhs_text)
    rhs = _normalize_pronunciation(rhs_text)
    if lhs == rhs:
        return 0.0
    return float(_KANA_DISTANCE_CALCULATOR.calculate(lhs, rhs))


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
            pronunciation = _normalize_pronunciation(row.get("pronunciation", ""))
            noun_id = row.get("id", "")
            if not surface:
                continue
            entries.append(
                NounEntry(
                    surface=surface,
                    pronunciation=pronunciation,
                    noun_id=noun_id,
                )
            )

    return entries


def rank_by_edit_distance(
    target: str,
    entries: Sequence[NounEntry],
    *,
    top_n: int = 100,
) -> tuple[float, list[RankedResult]]:
    """Rank entire vocabulary purely by edit distance."""
    target_pronunciation = _normalize_pronunciation(target)
    ranked: list[RankedResult] = []
    start = perf_counter()

    for entry in entries:
        entry_pronunciation = _entry_pronunciation(entry)
        distance = _kana_distance(target_pronunciation, entry_pronunciation)
        ranked.append(
            RankedResult(
                surface=entry.surface,
                pronunciation=entry_pronunciation,
                noun_id=entry.noun_id,
                distance=distance,
            )
        )

    ranked.sort(key=lambda result: (result.distance, result.surface))
    elapsed = perf_counter() - start
    return elapsed, ranked[:top_n]




def format_results(results: Iterable[RankedResult], limit: int) -> list[str]:
    lines: list[str] = []
    for rank, result in enumerate(results, start=1):
        lines.append(
            f"{rank:>3}. dist={result.distance:0.3f} "
            f"surface={result.surface} pronunciation={result.pronunciation} id={result.noun_id}"
        )
        if rank >= limit:
            break
    return lines
