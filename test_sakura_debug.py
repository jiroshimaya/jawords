#!/usr/bin/env python
"""Debug script for sakura vowel matching."""

from jawords.llm_predictor import (
    beam_search_vowel_matching,
    text_to_kana,
    kana_to_vowels,
)

print("Target: さくら")
target_vowels = kana_to_vowels(text_to_kana("さくら"))
print(f"Target vowel pattern: {target_vowels} (length: {len(target_vowels)})")
print("Loading model: rinna/japanese-gpt2-medium...")

results = beam_search_vowel_matching(
    target_vowels=target_vowels,
    beam_width=10,
    max_length=20,
)

print(f"Starting beam search (beam_width=10, max_length=20)...")
print()

# すべての結果を表示
print(f"Total results: {len(results)}")
print()
for i, candidate in enumerate(results[:10], 1):
    kana = text_to_kana(candidate.text)
    vowels = kana_to_vowels(kana)
    print(f" {i}. '{candidate.text}'")
    print(f"    └─ vowels: {vowels} | remaining: '{candidate.remaining_vowels}' | score: {candidate.score:.3f}")
