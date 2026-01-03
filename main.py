from __future__ import annotations

import argparse
from typing import Sequence

from similarity_search import (
    RankedResult,
    format_results,
    load_nouns,
    rank_by_edit_distance,
    rank_with_jaccard_prefilter,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare brute-force and Jaccard-filtered edit-distance search."
    )
    parser.add_argument("target", help="検索対象の単語")
    parser.add_argument(
        "--csv-path",
        default="nouns.csv",
        help="名詞一覧CSVへのパス (default: nouns.csv)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=100,
        help="取得する上位件数 (default: 100)",
    )
    parser.add_argument(
        "--filter-size",
        type=int,
        default=1000,
        help="Jaccardフィルタで残す候補数 (default: 1000)",
    )
    parser.add_argument(
        "--preview",
        type=int,
        default=10,
        help="表示する上位件数 (default: 10)",
    )
    return parser.parse_args()


def print_results(title: str, elapsed: float, results: Sequence[RankedResult], preview: int) -> None:
    print(f"\n[{title}]")
    print(f"  計算時間: {elapsed:.3f} 秒")
    print(f"  トップ{len(results)}件中 上位{min(preview, len(results))}件を表示")
    for line in format_results(results, preview):
        print(f"    {line}")


def main() -> None:
    args = parse_args()
    nouns = load_nouns(args.csv_path)
    print(f"辞書件数: {len(nouns)} / 対象語: {args.target}")

    brute_elapsed, brute_results = rank_by_edit_distance(
        args.target, nouns, top_n=args.top
    )
    jaccard_elapsed, jaccard_results, filtered = rank_with_jaccard_prefilter(
        args.target,
        nouns,
        filter_size=args.filter_size,
        top_n=args.top,
    )

    print_results("愚直 (全件で編集距離)", brute_elapsed, brute_results, args.preview)
    print_results(
        f"Jaccardフィルタ→編集距離 (候補{filtered}件)",
        jaccard_elapsed,
        jaccard_results,
        args.preview,
    )

    brute_set = {result.surface for result in brute_results}
    jaccard_set = {result.surface for result in jaccard_results}
    overlap = brute_set & jaccard_set
    prefix_match = 0
    for brute_result, jaccard_result in zip(brute_results, jaccard_results):
        if brute_result.surface == jaccard_result.surface:
            prefix_match += 1
        else:
            break
    comparable = min(len(brute_results), len(jaccard_results))
    print("\n[比較まとめ]")
    print(f"  愚直法: {brute_elapsed:.3f}s, Jaccard法: {jaccard_elapsed:.3f}s")
    print(
        f"  トップ{args.top}のうち共通 {len(overlap)} 件 ( {len(overlap) / max(1, len(brute_set)) * 100:.1f}% )"
    )
    if comparable:
        print(
            f"  順位一致: トップ{prefix_match}件まで一致 (比較対象 {comparable}件)"
        )
    else:
        print("  順位一致: 比較対象なし")


if __name__ == "__main__":
    main()
