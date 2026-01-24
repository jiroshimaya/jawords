#!/usr/bin/env python
"""Debug fugashi feature structure."""

import fugashi

tagger = fugashi.Tagger()

test_words = ["今日", "は", "いい", "天気"]

for text in test_words:
    print(f"\n=== {text} ===")
    for word in tagger(text):
        print(f"表層形: {word.surface}")
        print(f"品詞: {word.pos}")
        print(f"feature: {word.feature}")
        print(f"feature length: {len(word.feature)}")
        for i, feat in enumerate(word.feature):
            print(f"  [{i}]: {feat}")
