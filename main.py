from __future__ import annotations

import argparse
from pathlib import Path
from time import perf_counter
from typing import Sequence

import fugashi

from jawords.phonetic_filter import (
    NounEntry,
    RankedResult,
    format_results,
    load_nouns,
    rank_by_edit_distance,
    filter_by_edit_distance,
    _kana_distance,
    _normalize_pronunciation,
    _entry_pronunciation,
)
from jawords.semantic_filter import ExtendedFAISS


# MeCab tagger for pronunciation extraction
_TAGGER = fugashi.Tagger()


def get_pronunciation(text: str) -> str:
    """Extract pronunciation from text using MeCab."""
    text = text.strip()
    if not text:
        return ""
    
    words = _TAGGER(text)
    pronunciations = []
    
    for word in words:
        # UniDicの場合、feature[7]に発音が格納されている
        if word.feature.pron:
            pronunciations.append(word.feature.pron)
        else:
            # 発音が取得できない場合は表層形を使用
            pronunciations.append(word.surface)
    
    return "".join(pronunciations)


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
    parser.add_argument(
        "--store-path",
        help="FAISSベクトルストアを保存/読み込みするディレクトリパス",
    )
    parser.add_argument(
        "--load-store",
        action="store_true",
        help="指定されたstore-pathから既存のベクトルストアを読み込む",
    )
    parser.add_argument(
        "--semantic-top",
        type=int,
        default=1000,
        help="semantic filterで取得する上位件数 (default: 1000)",
    )
    parser.add_argument(
        "--use-hybrid",
        action="store_true",
        help="semantic filter + phonetic filterのハイブリッド検索を実行",
    )
    parser.add_argument(
        "--reverse-hybrid",
        action="store_true",
        help="phonetic filter + semantic filterの逆順ハイブリッド検索を実行",
    )
    parser.add_argument(
        "--phonetic-threshold",
        type=float,
        help="phonetic filterのしきい値（編集距離の最大値）",
    )
    parser.add_argument(
        "--semantic-target",
        help="semantic filterで使用する単語（指定しない場合はtargetを使用）",
    )
    parser.add_argument(
        "--phonetic-target",
        help="phonetic filterで使用する単語（指定しない場合はtargetを使用）",
    )
    return parser.parse_args()


def print_results(title: str, elapsed: float, results: Sequence[RankedResult], preview: int) -> None:
    print(f"\n[{title}]")
    print(f"  計算時間: {elapsed:.3f} 秒")
    print(f"  トップ{len(results)}件中 上位{min(preview, len(results))}件を表示")
    for line in format_results(results, preview):
        print(f"    {line}")


def rank_phonetic_results_by_semantic(
    target: str,
    phonetic_results: list[RankedResult],
    store: ExtendedFAISS,
    *,
    top_n: int = 100,
) -> tuple[float, list]:
    """Rank phonetic filter results by semantic similarity.
    
    Returns results with both distance and similarity attributes.
    """
    start = perf_counter()
    
    # phonetic結果からIDセットを作成
    candidate_ids = {result.noun_id for result in phonetic_results}
    
    # semantic searchを実行
    semantic_results = store.search_within_candidates(
        target,
        candidate_ids,
        top_k=top_n,
    )
    
    elapsed = perf_counter() - start
    return elapsed, semantic_results


def format_hybrid_results_reverse(results: Sequence, limit: int) -> list[str]:
    """Format results from reverse hybrid search (phonetic -> semantic)."""
    lines: list[str] = []
    for rank, result in enumerate(results, start=1):
        lines.append(
            f"{rank:>3}. similarity={result.similarity:.3f} "
            f"surface={result.surface} pronunciation={result.pronunciation} id={result.noun_id}"
        )
        if rank >= limit:
            break
    return lines


def rank_semantic_results_by_phonetic(
    target: str,
    semantic_results: list,
    *,
    top_n: int = 100,
) -> tuple[float, list[RankedResult]]:
    """Rank semantic filter results by phonetic similarity."""
    # targetの発音を取得（漢字の場合はMeCabで変換）
    target_pronunciation = get_pronunciation(target)
    if not target_pronunciation:
        target_pronunciation = _normalize_pronunciation(target)
    
    ranked: list[RankedResult] = []
    start = perf_counter()

    for result in semantic_results:
        # semantic_resultからNounEntryを作成
        entry = NounEntry(
            surface=result.surface,
            pronunciation=result.pronunciation,
            noun_id=result.noun_id,
        )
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


def main() -> None:
    args = parse_args()
    nouns = load_nouns(args.csv_path)
    
    # hybrid系のオプションが競合していないかチェック
    if args.use_hybrid and args.reverse_hybrid:
        raise SystemExit("--use-hybrid と --reverse-hybrid は同時に指定できません")
    
    # semantic/phonetic用のtargetを決定
    semantic_target = args.semantic_target if args.semantic_target else args.target
    phonetic_target = args.phonetic_target if args.phonetic_target else args.target
    
    print(f"辞書件数: {len(nouns)}")
    print(f"対象語: {args.target}")
    if args.semantic_target or args.phonetic_target:
        print(f"  - semantic filter用: {semantic_target}")
        print(f"  - phonetic filter用: {phonetic_target}")

    if args.use_hybrid:
        # ハイブリッド検索: semantic filter -> phonetic filter
        store_path = Path(args.store_path) if args.store_path else None

        if args.load_store and store_path is None:
            raise SystemExit("--load-store を使う場合は --store-path でディレクトリを指定してください")

        # Semantic filterの実行
        semantic_start = perf_counter()
        if args.load_store and store_path:
            store = ExtendedFAISS.load_local(str(store_path))
        else:
            store = ExtendedFAISS.from_csv(args.csv_path)
        
        semantic_results = store.search(
            semantic_target,
            top_k=args.semantic_top,
        )
        semantic_elapsed = perf_counter() - semantic_start

        print(f"\n[Semantic Filter (中間結果)]")
        print(f"  計算時間: {semantic_elapsed:.3f} 秒")
        print(f"  取得件数: {len(semantic_results)} 件")

        # Phonetic filterで再ランキング
        phonetic_elapsed, hybrid_results = rank_semantic_results_by_phonetic(
            phonetic_target, semantic_results, top_n=args.top
        )

        print_results(
            f"Hybrid (Semantic top {args.semantic_top} → Phonetic)", 
            semantic_elapsed + phonetic_elapsed, 
            hybrid_results, 
            args.preview
        )
    
    elif args.reverse_hybrid:
        # 逆順ハイブリッド検索: phonetic filter -> semantic filter
        store_path = Path(args.store_path) if args.store_path else None

        if args.load_store and store_path is None:
            raise SystemExit("--load-store を使う場合は --store-path でディレクトリを指定してください")
        
        if args.phonetic_threshold is None:
            raise SystemExit("--reverse-hybrid を使う場合は --phonetic-threshold でしきい値を指定してください")

        # Phonetic filterの実行（しきい値でフィルタリング）
        phonetic_elapsed, phonetic_results = filter_by_edit_distance(
            phonetic_target,
            nouns,
            max_distance=args.phonetic_threshold,
        )

        print(f"\n[Phonetic Filter (中間結果)]")
        print(f"  計算時間: {phonetic_elapsed:.3f} 秒")
        print(f"  しきい値: {args.phonetic_threshold}")
        print(f"  取得件数: {len(phonetic_results)} 件")

        if len(phonetic_results) == 0:
            print("\n[警告] Phonetic filterで候補が見つかりませんでした。しきい値を大きくしてください。")
        else:
            # Semantic filterで再ランキング
            semantic_start = perf_counter()
            if args.load_store and store_path:
                store = ExtendedFAISS.load_local(str(store_path))
            else:
                store = ExtendedFAISS.from_csv(args.csv_path)
            
            semantic_elapsed, reverse_hybrid_results = rank_phonetic_results_by_semantic(
                semantic_target,
                phonetic_results,
                store,
                top_n=args.top,
            )
            semantic_elapsed += perf_counter() - semantic_start

            print(f"\n[Hybrid (Phonetic threshold {args.phonetic_threshold} → Semantic)]")
            print(f"  計算時間: {phonetic_elapsed + semantic_elapsed:.3f} 秒")
            print(f"  トップ{len(reverse_hybrid_results)}件中 上位{min(args.preview, len(reverse_hybrid_results))}件を表示")
            for line in format_hybrid_results_reverse(reverse_hybrid_results, args.preview):
                print(f"    {line}")
    
    else:
        # 従来の処理: phonetic filterのみ
        brute_elapsed, brute_results = rank_by_edit_distance(
            phonetic_target, nouns, top_n=args.top
        )

        print_results("愚直 (全件で編集距離)", brute_elapsed, brute_results, args.preview)


if __name__ == "__main__":
    main()
