# BERT Mask Predictor

BERTを使用してマスクされた単語を予測し、候補語を取得するモジュールです。

## インストール

```bash
uv pip install torch transformers
```

## 使い方

### 基本的な使用例

```python
from jawords.bert_predictor import BertMaskPredictor

# BERTモデルを初期化
predictor = BertMaskPredictor()

# マスクされた位置の単語を予測
text = "今日の天気は[MASK]です"
candidates = predictor.predict_masked_word(text, top_k=10)

# 結果を表示
for word, prob in candidates:
    print(f"{word}: {prob:.4f}")
```

### 前後の文脈から予測

```python
# 前後の文脈を指定して予測
candidates = predictor.predict_with_context(
    prefix="彼は毎朝",
    suffix="を飲む",
    top_k=10
)
```

### バッチ予測

```python
# 複数のテキストを一度に予測
texts = [
    "私は[MASK]が好きです",
    "彼女は[MASK]を読んでいます",
    "東京は[MASK]です",
]

results = predictor.batch_predict(texts, top_k=5)
for text, candidates in zip(texts, results):
    print(f"{text}: {[word for word, _ in candidates]}")
```

## 特徴

- **日本語対応**: 東北大学のBERTモデル(`cl-tohoku/bert-base-japanese-v3`)をデフォルトで使用
- **柔軟な予測**: テキスト内の[MASK]トークンを予測
- **バッチ処理**: 複数のテキストを効率的に処理
- **確率付き結果**: 各候補語の確率を取得可能

## API リファレンス

### `BertMaskPredictor`

#### `__init__(model_name: str = "cl-tohoku/bert-base-japanese-v3")`

BertMaskPredictorを初期化します。

**パラメータ:**
- `model_name`: 使用するBERTモデルの名前

#### `predict_masked_word(text: str, top_k: int = 10) -> List[Tuple[str, float]]`

マスクされた位置の単語を予測します。

**パラメータ:**
- `text`: マスクトークン[MASK]を含むテキスト
- `top_k`: 返す候補の数

**戻り値:**
- (単語, 確率)のタプルのリスト（確率の降順）

#### `predict_with_context(prefix: str, suffix: str = "", top_k: int = 10) -> List[Tuple[str, float]]`

前後の文脈から単語を予測します。

**パラメータ:**
- `prefix`: マスク位置より前のテキスト
- `suffix`: マスク位置より後のテキスト
- `top_k`: 返す候補の数

**戻り値:**
- (単語, 確率)のタプルのリスト（確率の降順）

#### `batch_predict(texts: List[str], top_k: int = 10) -> List[List[Tuple[str, float]]]`

複数のテキストに対してバッチ予測を行います。

**パラメータ:**
- `texts`: マスクトークン[MASK]を含むテキストのリスト
- `top_k`: 返す候補の数

**戻り値:**
- 各テキストに対する(単語, 確率)のタプルのリストのリスト

## サンプル実行

```bash
uv run python examples/bert_mask_prediction.py
```

## 注意事項

- 初回実行時は、BERTモデル(約447MB)がダウンロードされます
- GPU環境があれば自動的に使用されます
- CPUでも動作しますが、予測に時間がかかる場合があります
