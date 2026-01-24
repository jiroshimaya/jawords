"""
BERTの穴埋め予測結果を音韻類似度でソートするスクリプト
"""

from __future__ import annotations

import argparse
from time import perf_counter
from typing import List, Tuple

import fugashi

from jawords.bert_predictor import BertMaskPredictor
from jawords.phonetic_filter import _kana_distance, _normalize_pronunciation, vowel_edit_distance


# MeCab tagger for pronunciation extraction
_TAGGER = fugashi.Tagger()


def get_pronunciation(text: str) -> str:
    """Extract pronunciation from text using MeCab."""
    text = text.strip()
    if not text:
        return ""
    
    # ##で始まる単語（BERTのサブワードトークン）を除外
    if text.startswith("##"):
        text = text[2:]
    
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


def is_katakana_only(text: str) -> bool:
    """テキストがカタカナのみで構成されているかチェック"""
    if not text:
        return False
    # カタカナの範囲: ァ-ヶ (U+30A1 - U+30F6) および長音記号 ー (U+30FC)
    for char in text:
        if not ('\u30A1' <= char <= '\u30F6' or char == '\u30FC'):
            return False
    return True


def sort_bert_candidates_by_phonetic(
    bert_candidates: List[Tuple[str, float]],
    target_pronunciation: str,
    debug: bool = False,
) -> List[Tuple[str, float, float, str]]:
    """
    BERT予測結果を音韻類似度でソート

    Args:
        bert_candidates: (単語, BERT確率)のタプルのリスト
        target_pronunciation: 目標となる発音（カタカナまたはひらがな）
        debug: デバッグ情報を表示するか

    Returns:
        (単語, BERT確率, 音韻距離, 発音)のタプルのリスト（音韻距離の昇順）
    """
    # 目標発音を正規化
    normalized_target = _normalize_pronunciation(target_pronunciation)
    candidates_with_distance = []
    skipped_count = 0

    if debug:
        print(f"\n[デバッグ] 目標発音: {target_pronunciation} → {normalized_target}")
        print()

    for word, bert_prob in bert_candidates:
        # 単語から発音を取得（漢字の場合はMeCabで変換）
        word_pronunciation = get_pronunciation(word)
        if not word_pronunciation:
            word_pronunciation = word
        
        # 発音を正規化
        normalized_word = _normalize_pronunciation(word_pronunciation)
        
        # カタカナのみでない場合はスキップ
        if not is_katakana_only(normalized_word):
            skipped_count += 1
            if debug and skipped_count <= 5:
                print(f"  [スキップ] {word:>10} → {word_pronunciation:>10} → {normalized_word:>10} (カタカナ以外を含む)")
            continue
        
        # 母音距離を計算してチェック
        vowel_dist = vowel_edit_distance(normalized_target, normalized_word)
        if vowel_dist != 0.0:
            skipped_count += 1
            if debug and skipped_count <= 10:
                print(f"  [スキップ] {word:>10} → {word_pronunciation:>10} → {normalized_word:>10} (母音距離: {vowel_dist:.0f})")
            continue
        
        # 音韻距離を計算
        distance = _kana_distance(normalized_target, normalized_word)
        candidates_with_distance.append((word, bert_prob, distance, normalized_word))
        
        if debug and len(candidates_with_distance) <= 10:
            print(f"  {word:>10} → {word_pronunciation:>10} → {normalized_word:>10} (距離: {distance:.2f}, 母音距離: 0)")

    if debug and skipped_count > 0:
        print(f"\n[デバッグ] スキップした候補数: {skipped_count}")

    # 音韻距離でソート（距離が小さい順、同じ距離ならBERT確率の高い順）
    candidates_with_distance.sort(key=lambda x: (x[2], -x[1]))

    return candidates_with_distance


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="BERTの穴埋め予測を音韻類似度でソート"
    )
    parser.add_argument(
        "text",
        help="穴埋めするテキスト（[MASK]を含む）例: '今日の天気は[MASK]です'",
    )
    parser.add_argument(
        "target_pronunciation",
        help="目標となる発音（カタカナまたはひらがな）例: 'はれ' または 'ハレ'",
    )
    parser.add_argument(
        "--bert-top",
        type=int,
        default=100,
        help="BERTから取得する候補数 (default: 100)",
    )
    parser.add_argument(
        "--phonetic-top",
        type=int,
        default=10,
        help="音韻ソート後に表示する候補数 (default: 10)",
    )
    parser.add_argument(
        "--model",
        default="cl-tohoku/bert-base-japanese-v3",
        help="使用するBERTモデル (default: cl-tohoku/bert-base-japanese-v3)",
    )
    parser.add_argument(
        "--show-bert-only",
        action="store_true",
        help="BERTの予測結果のみを表示（音韻ソートなし）",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="デバッグ情報を表示",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print(f"テキスト: {args.text}")
    print(f"目標発音: {args.target_pronunciation}")
    print(f"モデル: {args.model}")
    print()

    # BERTモデルを初期化
    print("BERTモデルを読み込み中...")
    predictor = BertMaskPredictor(model_name=args.model)
    print("完了")
    print()

    # BERT予測を実行
    print(f"BERT予測を実行中（top-{args.bert_top}候補を取得）...")
    bert_start = perf_counter()
    bert_candidates = predictor.predict_masked_word(args.text, top_k=args.bert_top)
    bert_elapsed = perf_counter() - bert_start
    print(f"完了（{bert_elapsed:.3f}秒）")
    print()

    if args.show_bert_only:
        # BERTの予測結果のみを表示
        print("[BERT予測結果]")
        for rank, (word, prob) in enumerate(bert_candidates[:args.phonetic_top], 1):
            print(f"{rank:>3}. {word:>10} (BERT確率: {prob:.4f})")
    else:
        # 音韻類似度でソート
        print("音韻類似度を計算してソート中...")
        phonetic_start = perf_counter()
        sorted_candidates = sort_bert_candidates_by_phonetic(
            bert_candidates, args.target_pronunciation, debug=args.debug
        )
        phonetic_elapsed = perf_counter() - phonetic_start
        print(f"完了（{phonetic_elapsed:.3f}秒）")
        print()

        # 結果を表示
        print(f"[音韻ソート結果（上位{args.phonetic_top}件）]")
        print(f"総処理時間: {bert_elapsed + phonetic_elapsed:.3f}秒")
        print()
        for rank, (word, bert_prob, distance, pronunciation) in enumerate(
            sorted_candidates[:args.phonetic_top], 1
        ):
            print(
                f"{rank:>3}. {word:>10} [{pronunciation:>10}] "
                f"(音韻距離: {distance:>5.2f}, BERT確率: {bert_prob:.4f})"
            )


if __name__ == "__main__":
    main()
