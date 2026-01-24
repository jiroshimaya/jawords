#!/usr/bin/env python
"""Benchmark script for hybrid text_to_kana implementation."""

import time
from jawords.llm_predictor import text_to_kana

# テストケース（英数字あり/なしを混在）
test_cases = [
    ("今日", False),
    ("今日は", False),
    ("今日1", True),  # 英数字あり
    ("今日はいい天気", False),
    ("自然言語処理", False),
    ("機械学習の研究", False),
    ("Python3.12", True),  # 英数字あり
    ("AIと機械学習", True),  # 英数字あり
    ("今日はとても良い天気ですね", False),
    ("人工知能技術の発展により", False),
    ("GPT-4を使った実装", True),  # 英数字あり
    ("これは比較的長いテキストの例です。日本語の形態素解析は複雑な処理を必要とします。", False),
]

print("=" * 80)
print("ハイブリッド text_to_kana ベンチマーク")
print("=" * 80)

# ウォームアップ
print("\nウォームアップ中...")
_ = text_to_kana("テスト")
_ = text_to_kana("test123")
print("ウォームアップ完了\n")

# 各テストケースを測定
results = []
total_japanese_only = 0
total_with_alphanumeric = 0
count_japanese_only = 0
count_with_alphanumeric = 0

for text, has_alnum in test_cases:
    times = []
    
    # 各テキストを10回実行して平均を取る
    for _ in range(10):
        start = time.perf_counter()
        kana = text_to_kana(text)
        end = time.perf_counter()
        times.append((end - start) * 1000)  # ミリ秒に変換
    
    avg_time = sum(times) / len(times)
    
    results.append({
        'text': text,
        'kana': kana,
        'avg_ms': avg_time,
        'has_alnum': has_alnum,
    })
    
    if has_alnum:
        total_with_alphanumeric += avg_time
        count_with_alphanumeric += 1
    else:
        total_japanese_only += avg_time
        count_japanese_only += 1

# 結果を表示
print(f"{'テキスト':<35} {'カナ':<25} {'時間(ms)':<10} {'方法':<15}")
print("-" * 90)

for r in results:
    text_display = r['text'][:33] + '..' if len(r['text']) > 35 else r['text']
    kana_display = r['kana'][:23] + '..' if len(r['kana']) > 25 else r['kana']
    method = "pyopenjtalk" if r['has_alnum'] else "fugashi"
    print(f"{text_display:<35} {kana_display:<25} {r['avg_ms']:<10.2f} {method:<15}")

# 統計情報
print("\n" + "=" * 80)
print("統計情報:")
print("=" * 80)

avg_japanese = total_japanese_only / count_japanese_only if count_japanese_only > 0 else 0
avg_alphanumeric = total_with_alphanumeric / count_with_alphanumeric if count_with_alphanumeric > 0 else 0

print(f"\n日本語のみ（fugashi使用）:")
print(f"  平均時間: {avg_japanese:.2f} ms")
print(f"  ケース数: {count_japanese_only}")

print(f"\n英数字含む（pyopenjtalk使用）:")
print(f"  平均時間: {avg_alphanumeric:.2f} ms")
print(f"  ケース数: {count_with_alphanumeric}")

print(f"\n全体:")
all_times = [r['avg_ms'] for r in results]
print(f"  平均時間: {sum(all_times) / len(all_times):.2f} ms")
print(f"  最速: {min(all_times):.2f} ms")
print(f"  最遅: {max(all_times):.2f} ms")

# ビームサーチでの推定（英数字含む率を考慮）
print("\n" + "=" * 80)
print("ビームサーチでの推定実行時間:")
print("=" * 80)

# 英数字を含む確率を20%と仮定
alphanumeric_ratio = 0.2
weighted_avg = avg_japanese * (1 - alphanumeric_ratio) + avg_alphanumeric * alphanumeric_ratio

scenarios = [
    ("現在の設定", 5, 20, 20),
    ("高速設定", 5, 10, 20),
]

for name, beam_width, candidates, steps in scenarios:
    total_calls = beam_width * candidates * steps
    estimated_time = (total_calls * weighted_avg) / 1000
    
    print(f"\n{name}:")
    print(f"  beam_width={beam_width}, candidates={candidates}, steps={steps}")
    print(f"  推定呼び出し回数: {total_calls:,}")
    print(f"  推定実行時間: {estimated_time:.1f} 秒")
    print(f"  (英数字含む率 {alphanumeric_ratio*100:.0f}% を想定)")
