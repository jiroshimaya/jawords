#!/usr/bin/env python
"""ひらがなLLM (hiragana-gpt2-xsmall) を使った母音マッチングスクリプト"""

import json
import logging
import os
from typing import Dict, List, Optional, Sequence, Union
import torch
from transformers import AutoModelForCausalLM
from transformers.tokenization_utils import AddedToken, PreTrainedTokenizer

# ログレベルをINFOに設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s.%(msecs)03d [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)

from jawords.llm_predictor import (
    beam_search_vowel_matching,
    text_to_kana,
    kana_to_vowels,
)


# Hugging Faceのページから取得したCharacterTokenizer
class CharacterTokenizer(PreTrainedTokenizer):
    def __init__(
        self, characters: Sequence[str] = "", model_max_length: int = 1024, **kwargs
    ):
        self.characters = characters
        self.model_max_length = model_max_length
        cls_token = AddedToken("[CLS]", lstrip=False, rstrip=False)
        sep_token = AddedToken("[SEP]", lstrip=False, rstrip=False)
        bos_token = AddedToken("[BOS]", lstrip=False, rstrip=False)
        eos_token = AddedToken("[EOS]", lstrip=False, rstrip=False)
        mask_token = AddedToken("[MASK]", lstrip=True, rstrip=False)
        pad_token = AddedToken("[PAD]", lstrip=False, rstrip=False)
        unk_token = AddedToken("[UNK]", lstrip=False, rstrip=False)

        self._vocab_str_to_int = {
            "[CLS]": 0,
            "[SEP]": 1,
            "[BOS]": 2,
            "[MASK]": 3,
            "[PAD]": 4,
            "[EOS]": 5,
            "[UNK]": 6,
            **{ch: i + 7 for i, ch in enumerate(characters)},
        }
        self._vocab_int_to_str = {v: k for k, v in self._vocab_str_to_int.items()}

        super().__init__(
            bos_token=bos_token,
            eos_token=eos_token,
            sep_token=sep_token,
            cls_token=cls_token,
            pad_token=pad_token,
            mask_token=mask_token,
            unk_token=unk_token,
            add_prefix_space=False,
            model_max_length=model_max_length,
            **kwargs,
        )

    @property
    def vocab_size(self) -> int:
        return len(self._vocab_str_to_int)

    def get_vocab(self):
        return self._vocab_str_to_int

    def _tokenize(self, text: str) -> List[str]:
        return list(text)

    def _convert_token_to_id(self, token: str) -> int:
        return self._vocab_str_to_int.get(token, self._vocab_str_to_int["[UNK]"])

    def _convert_id_to_token(self, index: int) -> str:
        return self._vocab_int_to_str[index]

    def convert_tokens_to_string(self, tokens):
        return "".join(tokens)

    def build_inputs_with_special_tokens(
        self, token_ids_0: List[int], token_ids_1: Optional[List[int]] = None
    ) -> List[int]:
        sep = [self.sep_token_id]
        cls = [self.cls_token_id]
        result = cls + token_ids_0 + sep
        if token_ids_1 is not None:
            result += token_ids_1 + sep
        return result

    def get_special_tokens_mask(
        self,
        token_ids_0: List[int],
        token_ids_1: Optional[List[int]] = None,
        already_has_special_tokens: bool = False,
    ) -> List[int]:
        if already_has_special_tokens:
            return super().get_special_tokens_mask(
                token_ids_0=token_ids_0,
                token_ids_1=token_ids_1,
                already_has_special_tokens=True,
            )

        result = [1] + ([0] * len(token_ids_0)) + [1]
        if token_ids_1 is not None:
            result += ([0] * len(token_ids_1)) + [1]
        return result

    def create_token_type_ids_from_sequences(
        self, token_ids_0: List[int], token_ids_1: Optional[List[int]] = None
    ) -> List[int]:
        sep = [self.sep_token_id]
        cls = [self.cls_token_id]

        result = len(cls + token_ids_0 + sep) * [0]
        if token_ids_1 is not None:
            result += len(token_ids_1 + sep) * [1]
        return result

    def get_config(self) -> Dict:
        return {
            "char_ords": [ord(ch) for ch in self.characters],
            "model_max_length": self.model_max_length,
        }

    @classmethod
    def from_config(cls, config: Dict) -> "CharacterTokenizer":
        cfg = {}
        cfg["characters"] = [chr(i) for i in config["char_ords"]]
        cfg["model_max_length"] = config["model_max_length"]
        return cls(**cfg)

    def save_pretrained(self, save_directory: Union[str, os.PathLike], **kwargs):
        cfg_file = os.path.join(save_directory, "tokenizer_config.json")
        cfg = self.get_config()
        with open(cfg_file, "w") as f:
            json.dump(cfg, f, indent=4)

    @classmethod
    def _from_pretrained(
        cls,
        resolved_vocab_files,
        pretrained_model_name_or_path,
        init_configuration,
        *init_inputs,
        token=None,
        cache_dir=None,
        local_files_only=False,
        _commit_hash=None,
        _is_local=False,
        trust_remote_code=False,
        **kwargs,
    ):
        config_file = resolved_vocab_files["tokenizer_config_file"]
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
        return cls.from_config(config)

print("=== ひらがなLLM 母音マッチングテスト ===\n")
print("モデル: hukuda222/hiragana-gpt2-xsmall\n")

# デバイスの決定
if torch.cuda.is_available():
    device = "cuda"
elif torch.backends.mps.is_available():
    device = "mps"
else:
    device = "cpu"

print(f"Loading model on {device}...")
tokenizer = CharacterTokenizer.from_pretrained("hukuda222/hiragana-gpt2-xsmall")
model = AutoModelForCausalLM.from_pretrained("hukuda222/hiragana-gpt2-xsmall")
model.to(device)
model.eval()
print("Model loaded successfully!\n")

# テストケース
test_cases = [
    ("さくら", "aua", "", ""),  # 「さくら」の母音パターン
    ("こんにちは", "oiia", "", ""),  # 文脈付き
    ("ありがとう", "aiaou", "", ""),  # 空から始める
]

for original_text, target_vowels, initial_text, context_text in test_cases:
    print(f"元のテキスト: {original_text}")
    print(f"目標母音パターン: {target_vowels}")
    print(f"初期テキスト: '{initial_text}'")
    print(f"文脈テキスト: '{context_text}'")
    print(f"ビームサーチを実行中...\n")
    
    try:
        results = beam_search_vowel_matching(
            target_vowels=target_vowels,
            beam_width=20,
            max_length=20,
            initial_text=initial_text,
            context=context_text,
            max_candidates_per_beam=50,
            tokenizer=tokenizer,  # カスタムトークナイザーを渡す
            model=model,  # カスタムモデルを渡す
            device=device,
        )
        
        print(f"生成された候補数: {len(results)}\n")
        
        # 完全一致した候補を表示
        perfect_matches = [r for r in results if not r.remaining_vowels]
        if perfect_matches:
            print(f"完全一致した候補 ({len(perfect_matches)}個):")
            for i, candidate in enumerate(perfect_matches[:10], 1):
                kana = text_to_kana(candidate.text)
                vowels = kana_to_vowels(kana)
                print(f"  {i}. {candidate.text}")
                print(f"     カナ: {kana}, 母音: {vowels}, スコア: {candidate.score:.2f}")
        else:
            print("完全一致した候補なし")
            print("\n部分一致の上位候補:")
            for i, candidate in enumerate(results[:5], 1):
                kana = text_to_kana(candidate.text)
                vowels = kana_to_vowels(kana)
                print(f"  {i}. {candidate.text}")
                print(f"     カナ: {kana}, 母音: {vowels}")
                print(f"     残り母音: {candidate.remaining_vowels}, スコア: {candidate.score:.2f}")
        
    except Exception as e:
        print(f"エラー: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*60 + "\n")
