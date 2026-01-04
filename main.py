from __future__ import annotations

import argparse
from typing import Sequence

from similarity_search import RankedResult, format_results, load_nouns, rank_by_edit_distance


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Search similar nouns by kana edit distance.")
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

    print_results("愚直 (全件で編集距離)", brute_elapsed, brute_results, args.preview)


if __name__ == "__main__":
    main()
