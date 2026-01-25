#!/usr/bin/env python
"""Test script for sakura vowel matching."""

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

# 完全一致した候補を表示
perfect_matches = [r for r in results if not r.remaining_vowels]
print(f"Completed! Found {len(perfect_matches)} exact matches out of {len(results)} results.")
print()
print("=" * 60)
print(f"Exact matches ({len(perfect_matches)}):")
print("=" * 60)

for i, candidate in enumerate(perfect_matches[:10], 1):
    kana = text_to_kana(candidate.text)
    vowels = kana_to_vowels(kana)
    print(f" {i}. {candidate.text}")
    print(f"    └─ vowels: {vowels} | score: {candidate.score:.3f}")
