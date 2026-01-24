#!/usr/bin/env python
"""Test script for get_next_word_predictions with local LLM."""

from jawords.llm_predictor import get_next_word_predictions, text_to_kana, kana_to_vowels

# テストコンテキスト
contexts = [
    "今日は",
    "自然言語処理は",
    "機械学習の",
]

print("=== 次単語予測テスト（ローカルLLM） ===\n")

for context in contexts:
    print(f"文脈: {context}")
    try:
        predictions = get_next_word_predictions(context, top_k=10)
        print(f"予測される次の単語:")
        for i, word in enumerate(predictions, 1):
            kana = text_to_kana(word)
            vowels = kana_to_vowels(kana)
            print(f"  {i}. {word} (カナ: {kana}, 母音: {vowels})")
    except Exception as e:
        print(f"  エラー: {e}")
    print()
