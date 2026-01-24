#!/usr/bin/env python
"""Example usage of LLM vowel matching without API key.

This demonstrates the vowel pattern extraction functionality
without making actual API calls.
"""

from jawords.llm_predictor import _extract_vowel_pattern

# 例1: 基本的な母音パターン抽出
print("=" * 60)
print("母音パターン抽出の例")
print("=" * 60)

examples = [
    "こんにちは",
    "さくら",
    "トウキョウ",
    "おはよう",
    "ありがとう",
    "カタカナ",
]

for text in examples:
    pattern = _extract_vowel_pattern(text)
    print(f"{text:15s} → {pattern}")

print("\n" + "=" * 60)
print("同じ母音パターンを持つ言葉の例")
print("=" * 60)

# 例2: 同じ母音パターンを持つ言葉
groups = {
    "aua": ["さくら", "マグマ", "タブラ"],
    "oiia": ["コチラハ", "トチビタ", "ボキビラ"],
    "aaaa": ["カタカナ", "ハタハナ", "サバサバ"],
}

for pattern, words in groups.items():
    print(f"\n母音パターン: {pattern}")
    for word in words:
        actual_pattern = _extract_vowel_pattern(word)
        match = "✓" if actual_pattern == pattern else "✗"
        print(f"  {match} {word:15s} → {actual_pattern}")

print("\n" + "=" * 60)
print("LLM生成機能を使う場合")
print("=" * 60)
print("""
環境変数 OPENAI_API_KEY を設定してから以下を実行:

  uv run python generate_vowel_matched.py "こんにちは"

または

  uv run python generate_vowel_matched.py "こんにちは" --api-key YOUR_API_KEY

詳細は docs/llm_vowel_matching.md を参照してください。
""")
