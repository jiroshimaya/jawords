#!/usr/bin/env python
"""Simple test for empty initial text."""

from jawords.llm_predictor import beam_search_vowel_matching
import logging

logging.basicConfig(
    level=logging.DEBUG, 
    format='%(asctime)s.%(msecs)03d [%(levelname)s] %(message)s', 
    datefmt='%H:%M:%S'
)

print('Testing empty initial text with short vowel pattern...')
results = beam_search_vowel_matching(
    target_vowels='ai',  # 短い母音パターン
    beam_width=3,
    max_length=10,
    initial_text='',
    max_candidates_per_beam=20,
)
print(f'\nResults: {len(results)} candidates')
for i, r in enumerate(results[:5], 1):
    print(f'{i}. {r.text} (remaining: {r.remaining_vowels}, score: {r.score:.2f})')
