"""
BERTを使用してマスクされた単語を予測するモジュール
"""

from typing import List, Tuple
import torch
from transformers import BertTokenizer, BertForMaskedLM


class BertMaskPredictor:
    """BERTを使用してマスク位置の単語候補を予測するクラス"""

    def __init__(self, model_name: str = "cl-tohoku/bert-base-japanese-v3"):
        """
        BertMaskPredictorを初期化

        Args:
            model_name: 使用するBERTモデルの名前
                       デフォルトは東北大のBERTモデル
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = BertTokenizer.from_pretrained(model_name)
        self.model = BertForMaskedLM.from_pretrained(model_name)
        self.model.to(self.device)
        self.model.eval()

    def predict_masked_word(
        self, text: str, top_k: int = 10
    ) -> List[Tuple[str, float]]:
        """
        マスクされた位置の単語を予測

        Args:
            text: マスクトークン[MASK]を含むテキスト
            top_k: 返す候補の数

        Returns:
            (単語, 確率)のタプルのリスト（確率の降順）

        Example:
            >>> predictor = BertMaskPredictor()
            >>> text = "今日の天気は[MASK]です"
            >>> candidates = predictor.predict_masked_word(text, top_k=5)
            >>> for word, prob in candidates:
            ...     print(f"{word}: {prob:.4f}")
        """
        # [MASK]トークンに置き換え
        text = text.replace("[MASK]", self.tokenizer.mask_token)

        # トークナイズ
        inputs = self.tokenizer(text, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        # マスク位置を取得
        mask_token_index = torch.where(
            inputs["input_ids"] == self.tokenizer.mask_token_id
        )[1]

        if len(mask_token_index) == 0:
            raise ValueError("テキストに[MASK]トークンが含まれていません")

        # 予測
        with torch.no_grad():
            outputs = self.model(**inputs)
            predictions = outputs.logits

        # マスク位置の予測を取得
        mask_token_logits = predictions[0, mask_token_index[0], :]

        # ソフトマックスで確率に変換
        probs = torch.nn.functional.softmax(mask_token_logits, dim=-1)

        # Top-K候補を取得
        top_k_probs, top_k_indices = torch.topk(probs, top_k)

        # 結果をリストに変換
        candidates = []
        for i in range(top_k):
            token_id = top_k_indices[i].item()
            token = self.tokenizer.decode([token_id])
            prob = top_k_probs[i].item()
            candidates.append((token, prob))

        return candidates

    def predict_with_context(
        self, prefix: str, suffix: str = "", top_k: int = 10
    ) -> List[Tuple[str, float]]:
        """
        前後の文脈から単語を予測

        Args:
            prefix: マスク位置より前のテキスト
            suffix: マスク位置より後のテキスト
            top_k: 返す候補の数

        Returns:
            (単語, 確率)のタプルのリスト（確率の降順）

        Example:
            >>> predictor = BertMaskPredictor()
            >>> candidates = predictor.predict_with_context(
            ...     prefix="今日の天気は",
            ...     suffix="です",
            ...     top_k=5
            ... )
        """
        text = f"{prefix}[MASK]{suffix}"
        return self.predict_masked_word(text, top_k)

    def batch_predict(
        self, texts: List[str], top_k: int = 10
    ) -> List[List[Tuple[str, float]]]:
        """
        複数のテキストに対してバッチ予測

        Args:
            texts: マスクトークン[MASK]を含むテキストのリスト
            top_k: 返す候補の数

        Returns:
            各テキストに対する(単語, 確率)のタプルのリストのリスト

        Example:
            >>> predictor = BertMaskPredictor()
            >>> texts = ["今日の天気は[MASK]です", "私は[MASK]が好きです"]
            >>> results = predictor.batch_predict(texts, top_k=5)
        """
        results = []
        for text in texts:
            try:
                candidates = self.predict_masked_word(text, top_k)
                results.append(candidates)
            except Exception as e:
                print(f"予測エラー: {text} - {e}")
                results.append([])
        return results

    def get_token_predictions(
        self, text: str, mask_position: int, top_k: int = 10
    ) -> List[Tuple[str, float]]:
        """
        指定した位置のトークンを予測

        Args:
            text: 元のテキスト
            mask_position: マスクする文字位置（0始まり）
            top_k: 返す候補の数

        Returns:
            (単語, 確率)のタプルのリスト（確率の降順）

        Example:
            >>> predictor = BertMaskPredictor()
            >>> text = "今日の天気は晴れです"
            >>> # "晴れ"の位置をマスク
            >>> candidates = predictor.get_token_predictions(text, 6, top_k=5)
        """
        # 文字位置にマスクを挿入
        masked_text = text[:mask_position] + "[MASK]" + text[mask_position + 1 :]
        return self.predict_masked_word(masked_text, top_k)
