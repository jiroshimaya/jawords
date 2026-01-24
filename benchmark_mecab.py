#!/usr/bin/env python
"""Benchmark script comparing pyopenjtalk vs fugashi(MeCab) for pronunciation extraction."""

import time
import pyopenjtalk
import fugashi

# テストケース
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

def get_pronunciation_fugashi(text: str) -> str:
    """MeCab(fugashi)を使って発音を取得"""
    tagger = fugashi.Tagger()
    
    result = []
    for word in tagger(text):
        # UniDic形式: feature[9]が発音(pron)
        features = word.feature
        
        # 発音情報を取得
        pron = None
        if len(features) > 9 and features[9] and features[9] != '*':
            pron = features[9]
        
        if pron is None:
            # 発音情報がない場合は表層形をそのまま使用
            pron = word.surface
        
        result.append(pron)
    
    # カタカナのみを抽出
    pronunciation = ''.join(result)
    filtered = []
    for char in pronunciation:
        if ('\u30A1' <= char <= '\u30F6') or char == '\u30FC':
            filtered.append(char)
    
    return ''.join(filtered)

def get_pronunciation_pyopenjtalk(text: str) -> str:
    """pyopenjtalkを使って発音を取得"""
    kana = pyopenjtalk.g2p(text, kana=True)
    
    # カタカナのみを抽出
    result = []
    for char in kana:
        if ('\u30A1' <= char <= '\u30F6') or ('\u3041' <= char <= '\u3096') or char == '\u30FC':
            result.append(char)
    
    return ''.join(result)

print("=" * 80)
print("発音取得ベンチマーク: pyopenjtalk vs fugashi(MeCab)")
print("=" * 80)

# ウォームアップ
print("\nウォームアップ中...")
_ = get_pronunciation_pyopenjtalk("テスト")
_ = get_pronunciation_fugashi("テスト")
print("ウォームアップ完了\n")

# 結果を格納
results = []

for text in test_cases:
    # pyopenjtalk
    times_pyopenjtalk = []
    for _ in range(10):
        start = time.perf_counter()
        kana_pyo = get_pronunciation_pyopenjtalk(text)
        end = time.perf_counter()
        times_pyopenjtalk.append((end - start) * 1000)
    
    # fugashi
    times_fugashi = []
    for _ in range(10):
        start = time.perf_counter()
        kana_fugashi = get_pronunciation_fugashi(text)
        end = time.perf_counter()
        times_fugashi.append((end - start) * 1000)
    
    avg_pyo = sum(times_pyopenjtalk) / len(times_pyopenjtalk)
    avg_fugashi = sum(times_fugashi) / len(times_fugashi)
    speedup = avg_pyo / avg_fugashi
    
    results.append({
        'text': text,
        'kana_pyo': kana_pyo,
        'kana_fugashi': kana_fugashi,
        'avg_pyo': avg_pyo,
        'avg_fugashi': avg_fugashi,
        'speedup': speedup,
    })

# 結果を表示
print(f"{'テキスト':<25} {'pyopenjtalk':<12} {'fugashi':<12} {'高速化率':<10}")
print(f"{'':<25} {'(ms)':<12} {'(ms)':<12} {'(倍)':<10}")
print("-" * 70)

for r in results:
    text_display = r['text'][:23] + '..' if len(r['text']) > 25 else r['text']
    speedup_str = f"{r['speedup']:.1f}x" if r['speedup'] > 1 else f"0.{int(r['speedup']*10)}x"
    print(f"{text_display:<25} {r['avg_pyo']:<12.2f} {r['avg_fugashi']:<12.2f} {speedup_str:<10}")

# 統計情報
print("\n" + "=" * 80)
print("統計情報:")
print("=" * 80)
avg_pyo_all = sum(r['avg_pyo'] for r in results) / len(results)
avg_fugashi_all = sum(r['avg_fugashi'] for r in results) / len(results)
avg_speedup = avg_pyo_all / avg_fugashi_all

print(f"\npyopenjtalk:")
print(f"  平均: {avg_pyo_all:.2f} ms")
print(f"  最速: {min(r['avg_pyo'] for r in results):.2f} ms")
print(f"  最遅: {max(r['avg_pyo'] for r in results):.2f} ms")

print(f"\nfugashi(MeCab):")
print(f"  平均: {avg_fugashi_all:.2f} ms")
print(f"  最速: {min(r['avg_fugashi'] for r in results):.2f} ms")
print(f"  最遅: {max(r['avg_fugashi'] for r in results):.2f} ms")

print(f"\n全体的な高速化率: {avg_speedup:.1f}x")

# ビームサーチでの推定
print("\n" + "=" * 80)
print("ビームサーチでの推定実行時間:")
print("=" * 80)

scenarios = [
    ("現在の設定", 5, 20, 20),
    ("高速設定", 5, 10, 20),
]

for name, beam_width, candidates, steps in scenarios:
    total_calls = beam_width * candidates * steps
    
    time_pyo = (total_calls * avg_pyo_all) / 1000
    time_fugashi = (total_calls * avg_fugashi_all) / 1000
    
    print(f"\n{name} (beam={beam_width}, candidates={candidates}, steps={steps}):")
    print(f"  呼び出し回数: {total_calls:,}")
    print(f"  pyopenjtalk: {time_pyo:.1f} 秒")
    print(f"  fugashi:     {time_fugashi:.1f} 秒")
    print(f"  短縮時間:    {time_pyo - time_fugashi:.1f} 秒")

# 発音の一致を確認
print("\n" + "=" * 80)
print("発音の比較（最初の5ケース）:")
print("=" * 80)
for r in results[:5]:
    match = "✓" if r['kana_pyo'] == r['kana_fugashi'] else "✗"
    print(f"\n{match} {r['text']}")
    print(f"  pyopenjtalk: {r['kana_pyo']}")
    print(f"  fugashi:     {r['kana_fugashi']}")
