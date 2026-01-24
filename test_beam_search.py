#!/usr/bin/env python
"""Test script for beam search vowel matching."""

import logging

# ログレベルをINFOに設定（DEBUGだと出力が多すぎる）
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s.%(msecs)03d [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)

from jawords.llm_predictor import (
    beam_search_vowel_matching,
    text_to_kana,
    kana_to_vowels,
)

print("=== ビームサーチ母音マッチングテスト ===\n")

# テストケース
test_cases = [
    ("こんにちは", "oiia", "今日", ""),  # 「今日」で始める
    ("ありがとう", "aiaou", "", ""),  # 空から始める
    ("ありがとう", "aiaou", "", "今日は"),  # contextを使って文脈を与える
]

for original_text, target_vowels, initial_text, context_text in test_cases:
    print(f"元のテキスト: {original_text}")
    print(f"目標母音パターン: {target_vowels}")
    print(f"初期テキスト: '{initial_text}'")
    print(f"文脈テキスト: '{context_text}'")
    print(f"ビームサーチを実行中...\n")
    
    try:
        results = beam_search_vowel_matching(
            target_vowels=target_vowels,
            beam_width=20,  # 5から20に増やして探索範囲を拡大
            max_length=20,
            initial_text=initial_text,
            context=context_text,
            max_candidates_per_beam=50,  # 20から50に増やして候補を増やす
        )
        
        print(f"生成された候補数: {len(results)}\n")
        
        # 完全一致した候補を表示
        perfect_matches = [r for r in results if not r.remaining_vowels]
        if perfect_matches:
            print(f"完全一致した候補 ({len(perfect_matches)}個):")
            for i, candidate in enumerate(perfect_matches[:10], 1):
                kana = text_to_kana(candidate.text)
                vowels = kana_to_vowels(kana)
                print(f"  {i}. {candidate.text}")
                print(f"     カナ: {kana}, 母音: {vowels}, スコア: {candidate.score:.2f}")
        else:
            print("完全一致した候補なし")
            print("\n部分一致の上位候補:")
            for i, candidate in enumerate(results[:5], 1):
                kana = text_to_kana(candidate.text)
                vowels = kana_to_vowels(kana)
                print(f"  {i}. {candidate.text}")
                print(f"     カナ: {kana}, 母音: {vowels}")
                print(f"     残り母音: {candidate.remaining_vowels}, スコア: {candidate.score:.2f}")
        
    except Exception as e:
        print(f"エラー: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*60 + "\n")
