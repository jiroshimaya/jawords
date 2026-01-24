"""
BERT Mask Predictorの使用例
"""

from jawords.bert_predictor import BertMaskPredictor


def example_basic_prediction():
    """基本的なマスク予測の例"""
    print("=== 基本的なマスク予測 ===")
    predictor = BertMaskPredictor()

    text = "今日の天気は[MASK]です"
    print(f"入力テキスト: {text}")
    print()

    candidates = predictor.predict_masked_word(text, top_k=10)
    print("予測結果:")
    for i, (word, prob) in enumerate(candidates, 1):
        print(f"{i:2d}. {word:10s} (確率: {prob:.4f})")
    print()


def example_with_context():
    """文脈を指定した予測の例"""
    print("=== 文脈を指定した予測 ===")
    predictor = BertMaskPredictor()

    prefix = "彼は毎朝"
    suffix = "を飲む"
    print(f"前の文脈: {prefix}")
    print(f"後ろの文脈: {suffix}")
    print()

    candidates = predictor.predict_with_context(prefix, suffix, top_k=10)
    print("予測結果:")
    for i, (word, prob) in enumerate(candidates, 1):
        print(f"{i:2d}. {word:10s} (確率: {prob:.4f})")
    print()


def example_batch_prediction():
    """バッチ予測の例"""
    print("=== バッチ予測 ===")
    predictor = BertMaskPredictor()

    texts = [
        "私は[MASK]が好きです",
        "彼女は[MASK]を読んでいます",
        "東京は[MASK]です",
    ]

    results = predictor.batch_predict(texts, top_k=5)

    for text, candidates in zip(texts, results):
        print(f"入力: {text}")
        print("予測結果:")
        for i, (word, prob) in enumerate(candidates, 1):
            print(f"  {i}. {word:10s} (確率: {prob:.4f})")
        print()


def example_multiple_sentences():
    """複数の文での予測例"""
    print("=== 複数の文での予測 ===")
    predictor = BertMaskPredictor()

    examples = [
        "品質を[MASK]する",
        "環境を[MASK]する",
        "情報を[MASK]する",
        "データを[MASK]する",
    ]

    for text in examples:
        print(f"入力: {text}")
        candidates = predictor.predict_masked_word(text, top_k=5)
        words = [word for word, _ in candidates]
        print(f"候補: {', '.join(words)}")
        print()


if __name__ == "__main__":
    # 例1: 基本的な予測
    example_basic_prediction()

    # 例2: 文脈を指定した予測
    example_with_context()

    # 例3: バッチ予測
    example_batch_prediction()

    # 例4: 複数の文での予測
    example_multiple_sentences()
