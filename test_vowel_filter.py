#!/usr/bin/env python
"""Test script for vowel pattern filtering."""

from jawords.llm_predictor import (
    get_next_word_predictions, 
    filter_words_by_vowel_pattern,
    text_to_kana,
    kana_to_vowels,
)

print("=== 母音パターンフィルタリングテスト ===\n")

# テスト1: 次単語予測 + 母音フィルタリング
context = "今日は"
target_word = "いい天気"
target_kana = text_to_kana(target_word)
target_vowels = kana_to_vowels(target_kana)

print(f"文脈: {context}")
print(f"目標単語: {target_word}")
print(f"目標カナ: {target_kana}")
print(f"目標母音: {target_vowels}\n")

print("次単語予測を実行中...")
predictions = get_next_word_predictions(context, top_k=50)

print(f"\n予測された単語数: {len(predictions)}")
print(f"予測単語の一部: {predictions[:10]}\n")

print(f"母音パターン '{target_vowels}' でフィルタリング中...")
matched = filter_words_by_vowel_pattern(predictions, target_vowels)

print(f"\n一致した単語数: {len(matched)}")
if matched:
    print("一致した単語:")
    for word in matched:
        kana = text_to_kana(word)
        vowels = kana_to_vowels(kana)
        print(f"  - {word} (カナ: {kana}, 母音: {vowels})")
else:
    print("一致する単語が見つかりませんでした。")
