from __future__ import annotations

import csv
import heapq
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from time import perf_counter
from typing import Iterable, Sequence

import editdistance
import jamorasep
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
    """Normalize pronunciation text by converting hiragana to katakana."""
    normalized = (text or "").strip()
    # ひらがなをカタカナに変換（ord('あ') = 12354, ord('ア') = 12450, 差は96）
    result = []
    for char in normalized:
        if '\u3041' <= char <= '\u3096':  # ひらがな範囲
            result.append(chr(ord(char) + 96))
        else:
            result.append(char)
    return ''.join(result)


def _entry_pronunciation(entry: NounEntry) -> str:
    pronunciation = entry.pronunciation if entry.pronunciation else entry.surface
    return _normalize_pronunciation(pronunciation)


def _calculator_preprocess(text: str) -> list[str]:
    return list(_mora_sequence(text))


_KANA_DISTANCE_CALCULATOR = create_kana_distance_calculator(
    preprocess_func=_calculator_preprocess,
    distance_type = "hamming",
    vowel_ratio = 1.0,

)
def _kana_distance(lhs_text: str, rhs_text: str) -> float:
    lhs = _normalize_pronunciation(lhs_text)
    rhs = _normalize_pronunciation(rhs_text)
    if lhs == rhs:
        return 0.0
    try:
        return float(_KANA_DISTANCE_CALCULATOR.calculate(lhs, rhs))
    except (KeyError, ValueError):
        # 計算できない場合は長さの差の絶対値をベースに大きなペナルティを返す
        return float(abs(len(lhs) - len(rhs)) + max(len(lhs), len(rhs)))


def _extract_vowel_from_mora(mora: str) -> str:
    """Extract vowel from a single mora using jamorasep.
    
    Args:
        mora: Single mora string (e.g., "キャ", "ン", "ッ")
    
    Returns:
        Vowel part of the mora, or empty string if no vowel
    """
    try:
        simpleipa = jamorasep.parse(mora, output_format='simple-ipa')[0]
        if simpleipa:
            # 最後の要素が母音
            return simpleipa[-1]
        return ""
    except (IndexError, KeyError, ValueError):
        return ""


def _extract_vowels(text: str) -> str:
    """Extract vowels from katakana text using jamorasep.
    
    Removes long vowel marks (ー), hatsuon (ン), and sokuon (ッ) before extracting vowels.
    
    Args:
        text: Katakana text
    
    Returns:
        String of vowels corresponding to the input text
    
    Examples:
        >>> _extract_vowels("カタカナ")
        "aaaa"
        >>> _extract_vowels("トウキョウ")
        "oɯkjoɯ"
    """
    # ー、ン、ッを除去
    filtered = text.replace("ー", "").replace("ン", "").replace("ッ", "")
    
    if not filtered:
        return ""
    
    # モーラ分割
    morae = _mora_sequence(filtered)
    
    # 各モーラから母音を抽出
    vowels = []
    for mora in morae:
        vowel = _extract_vowel_from_mora(mora)
        if vowel:
            vowels.append(vowel)
    
    return ''.join(vowels)


def vowel_edit_distance(lhs_text: str, rhs_text: str) -> float:
    """Calculate edit distance based on vowels only.
    
    Extracts vowels from both texts and calculates their edit distance using editdistance.eval.
    This is useful for finding words with similar sound patterns.
    
    Args:
        lhs_text: First text (hiragana or katakana)
        rhs_text: Second text (hiragana or katakana)
    
    Returns:
        Edit distance between vowel sequences
    
    Examples:
        >>> vowel_edit_distance("カタカナ", "ハタハナ")
        0.0
        >>> vowel_edit_distance("キモチ", "キモイ")
        1.0
    """
    lhs = _normalize_pronunciation(lhs_text)
    rhs = _normalize_pronunciation(rhs_text)
    
    lhs_vowels = _extract_vowels(lhs)
    rhs_vowels = _extract_vowels(rhs)
    
    if lhs_vowels == rhs_vowels:
        return 0.0
    
    return float(editdistance.eval(lhs_vowels, rhs_vowels))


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


def filter_by_edit_distance(
    target: str,
    entries: Sequence[NounEntry],
    *,
    max_distance: float,
    top_n: int | None = None,
) -> tuple[float, list[RankedResult]]:
    """Filter vocabulary by edit distance threshold.
    
    Args:
        target: Target word for comparison
        entries: List of noun entries to filter
        max_distance: Maximum edit distance threshold (inclusive)
        top_n: Maximum number of results to return (None = all)
    
    Returns:
        Tuple of (elapsed_time, filtered_results)
    """
    target_pronunciation = _normalize_pronunciation(target)
    ranked: list[RankedResult] = []
    start = perf_counter()

    for entry in entries:
        entry_pronunciation = _entry_pronunciation(entry)
        distance = _kana_distance(target_pronunciation, entry_pronunciation)
        if distance <= max_distance:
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
    
    if top_n is not None:
        return elapsed, ranked[:top_n]
    return elapsed, ranked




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
