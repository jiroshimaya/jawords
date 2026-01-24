# LLM母音マッチング生成

`llm_predictor.py` は、指定した日本語の単語や文章と母音パターンが一致する自然な日本語をLLM（Large Language Model）を使って生成する機能を提供します。

## 概要

この機能は以下の手順で動作します:

1. **母音パターンの抽出**: 入力された日本語テキストから母音パターンを抽出
   - 長音記号（ー）、撥音（ン）、促音（ッ）は除外
   - 各モーラから母音部分のみを取り出す
   - 例: 「こんにちは」→ 「oɯiia」

2. **LLMによる候補生成**: OpenAI APIを使用して、同じ母音パターンを持つ日本語テキストを生成

3. **母音パターンによるフィルタリング**: 生成された候補の中から、実際に母音パターンが一致するものだけを抽出

## セットアップ

### 1. 依存関係のインストール

```bash
# OpenAI SDKを含む依存関係は pyproject.toml に含まれています
uv sync
```

### 2. OpenAI APIキーの設定

環境変数で設定:

```bash
export OPENAI_API_KEY="your-api-key-here"
```

または、コマンド実行時に `--api-key` オプションで指定できます。

## 使い方

### CLIツールとして使用

```bash
# 基本的な使い方
uv run python generate_vowel_matched.py "こんにちは"

# より多くの候補を生成
uv run python generate_vowel_matched.py "東京" --max-candidates 100 --max-results 20

# 文脈や制約を指定
uv run python generate_vowel_matched.py "さくら" --context "食べ物の名前"

# より創造的な出力（temperature を上げる）
uv run python generate_vowel_matched.py "おはよう" --temperature 1.5

# 別のモデルを使用
uv run python generate_vowel_matched.py "ありがとう" --model "gpt-4"
```

### Pythonコードから使用

```python
from jawords.llm_predictor import generate_vowel_matched_text

# 基本的な使い方
results = generate_vowel_matched_text(
    target="こんにちは",
    max_results=10
)

for result in results:
    print(f"{result.text} (母音: {result.vowel_pattern})")

# 文脈を指定して生成
results = generate_vowel_matched_text(
    target="さくら",
    context="動物の名前",
    max_candidates=50,
    max_results=10,
    temperature=1.2
)
```

### 表示機能付きの便利関数

```python
from jawords.llm_predictor import generate_and_display_vowel_matched_text

# 結果を整形して表示
generate_and_display_vowel_matched_text(
    target="こんにちは",
    max_results=10,
    context="挨拶以外の言葉"
)
```

## パラメータ

### `generate_vowel_matched_text()`

- `target` (str, 必須): 母音パターンの元となる日本語テキスト
- `max_candidates` (int, default=50): LLMに生成させる候補の数
- `max_results` (int, default=10): 返す結果の最大数
- `temperature` (float, default=1.0): LLMの創造性パラメータ（0.0〜2.0、高いほど多様）
- `context` (str, optional): 生成する文章の文脈や制約
- `model` (str, default="gpt-4o-mini"): 使用するOpenAIモデル
- `api_key` (str, optional): OpenAI APIキー（指定しない場合は環境変数から取得）
- `base_url` (str, optional): カスタムAPIエンドポイント（OpenAI互換API用）

## 実行例

```bash
$ uv run python generate_vowel_matched.py "こんにちは"

Target: こんにちは
Target vowel pattern: oɯiia

Generating up to 10 matches from 50 candidates...

Found 5 matches:

 1. 困ります
    └─ vowels: oɯiia
 2. 送りた
    └─ vowels: oɯiia
 3. 飲みな
    └─ vowels: oɯiia
 4. 言いな
    └─ vowels: oɯiia
 5. 遠い波
    └─ vowels: oɯiia
```

## 母音パターンについて

母音パターンは `jamorasep` を使用してモーラごとに抽出されます。

### 抽出ルール

1. **長音記号（ー）**: 除外
2. **撥音（ン）**: 除外
3. **促音（ッ）**: 除外
4. **その他のモーラ**: IPA形式で母音部分を抽出

### 例

| 入力 | モーラ分割 | 母音パターン |
|------|-----------|-------------|
| カタカナ | カ・タ・カ・ナ | aaaa |
| トウキョウ | ト・ウ・キ・ョ・ウ | oɯkjoɯ |
| コンニチハ | コ・ニ・チ・ハ | oɯiia |
| サクラ | サ・ク・ラ | aɯa |

## 注意事項

1. **API使用料**: OpenAI APIの使用には料金が発生します
2. **生成の成功率**: 母音パターンが複雑な場合、一致する候補が見つかりにくいことがあります
3. **`max_candidates` の調整**: 結果が少ない場合は、`max_candidates` を増やしてください
4. **`temperature` の調整**: 
   - 低い値（0.3-0.7）: より予測可能で自然な出力
   - 高い値（1.0-1.5）: より創造的で多様な出力

## トラブルシューティング

### APIキーエラー

```
Error: OpenAI API key not found
```

→ 環境変数 `OPENAI_API_KEY` を設定するか、`--api-key` オプションを使用してください。

### 一致する結果が見つからない

```
Found 0 matches.
```

→ `max_candidates` を増やすか、`temperature` を上げてみてください:

```bash
uv run python generate_vowel_matched.py "こんにちは" --max-candidates 100 --temperature 1.5
```

## 応用例

### 言葉遊び・しりとり

```python
# 同じ母音パターンを持つ別の言葉を探す
results = generate_vowel_matched_text("りんご", max_results=20)
```

### 歌詞や詩の作成

```python
# 特定の母音パターンで韻を踏む言葉を生成
results = generate_vowel_matched_text(
    "さくら",
    context="美しい情景を表す言葉",
    temperature=1.3
)
```

### 教育・学習

```python
# 特定の母音パターンを持つ単語リストの生成
results = generate_vowel_matched_text(
    "あいうえお",
    context="小学生向けの簡単な言葉",
    max_results=30
)
```
