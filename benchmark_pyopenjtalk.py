#!/usr/bin/env python
"""Benchmark script for pyopenjtalk.g2p."""

import time
import pyopenjtalk

# テストケース：様々な長さと複雑さのテキスト
test_cases = [
    "今日",
    "今日は",
    "今日1",
    "今日はいい天気",
    "自然言語処理",
    "機械学習の研究",
    "今日はとても良い天気ですね",
    "人工知能技術の発展により",
    "これは比較的長いテキストの例です。日本語の形態素解析は複雑な処理を必要とします。",
]

print("=" * 60)
print("pyopenjtalk.g2p() ベンチマーク")
print("=" * 60)

# ウォームアップ（最初の呼び出しは辞書読み込みなどで遅い）
print("\nウォームアップ中...")
_ = pyopenjtalk.g2p("テスト", kana=True)
print("ウォームアップ完了\n")

# 各テストケースを測定
results = []
for text in test_cases:
    times = []
    
    # 各テキストを10回実行して平均を取る
    for _ in range(10):
        start = time.perf_counter()
        kana = pyopenjtalk.g2p(text, kana=True)
        end = time.perf_counter()
        times.append((end - start) * 1000)  # ミリ秒に変換
    
    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)
    
    results.append({
        'text': text,
        'kana': kana,
        'avg_ms': avg_time,
        'min_ms': min_time,
        'max_ms': max_time,
    })

# 結果を表示
print(f"{'テキスト':<30} {'カナ':<25} {'平均(ms)':<10} {'最小(ms)':<10} {'最大(ms)':<10}")
print("-" * 90)

for r in results:
    text_display = r['text'][:28] + '..' if len(r['text']) > 30 else r['text']
    kana_display = r['kana'][:23] + '..' if len(r['kana']) > 25 else r['kana']
    print(f"{text_display:<30} {kana_display:<25} {r['avg_ms']:<10.2f} {r['min_ms']:<10.2f} {r['max_ms']:<10.2f}")

# 統計情報
print("\n" + "=" * 60)
print("統計情報:")
print("=" * 60)
all_avg_times = [r['avg_ms'] for r in results]
print(f"全体の平均時間: {sum(all_avg_times) / len(all_avg_times):.2f} ms")
print(f"最速: {min(all_avg_times):.2f} ms")
print(f"最遅: {max(all_avg_times):.2f} ms")

# ビームサーチでの推定
print("\n" + "=" * 60)
print("ビームサーチでの推定実行時間:")
print("=" * 60)
avg_per_call = sum(all_avg_times) / len(all_avg_times)

scenarios = [
    ("現在の設定", 5, 20, 20),
    ("高速設定", 5, 10, 20),
    ("最小設定", 3, 10, 10),
]

for name, beam_width, candidates, steps in scenarios:
    total_calls = beam_width * candidates * steps
    estimated_time = (total_calls * avg_per_call) / 1000  # 秒に変換
    print(f"\n{name}:")
    print(f"  beam_width={beam_width}, candidates={candidates}, steps={steps}")
    print(f"  推定呼び出し回数: {total_calls:,}")
    print(f"  推定実行時間: {estimated_time:.1f} 秒")
