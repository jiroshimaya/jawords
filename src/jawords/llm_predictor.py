"""LLM-based text prediction and vowel matching utilities."""

import logging
import os
import re
from dataclasses import dataclass

import fugashi
import jamorasep
import pyopenjtalk
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# ロガーの設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s.%(msecs)03d [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# fugashiのtaggerをグローバルに1回だけ初期化（高速化のため）
_fugashi_tagger = None

def _get_fugashi_tagger():
    """fugashiのtaggerをシングルトンとして取得"""
    global _fugashi_tagger
    if _fugashi_tagger is None:
        _fugashi_tagger = fugashi.Tagger()
    return _fugashi_tagger


def text_to_kana(text: str) -> str:
    """
    テキストを発音（カナ）に変換する関数
    英数字が含まれる場合はpyopenjtalk、それ以外はfugashi(MeCab)を使用
    
    Args:
        text: 変換元のテキスト（漢字やひらがなを含む日本語テキスト）
        
    Returns:
        カタカナ表記の発音文字列（記号などは除去される）
    """
    if not text:
        return ""
    
    logger.debug(f"text_to_kana start: {text[:20]}...")
    
    # 英数字が含まれているかチェック
    has_alphanumeric = bool(re.search(r'[a-zA-Z0-9]', text))
    
    if has_alphanumeric:
        # 英数字が含まれる場合はpyopenjtalkを使用
        logger.debug(f"  using pyopenjtalk (contains alphanumeric)")
        kana = pyopenjtalk.g2p(text, kana=True)
    else:
        # 日本語のみの場合はfugashiを使用（高速）
        logger.debug(f"  using fugashi (Japanese only)")
        tagger = _get_fugashi_tagger()
        kana_parts = []
        for word in tagger(text):
            # UniDic形式: feature[9]が発音(pron)
            features = word.feature
            if len(features) > 9 and features[9] and features[9] != '*':
                kana_parts.append(features[9])
            else:
                # 発音情報がない場合は表層形をそのまま使用
                kana_parts.append(word.surface)
        kana = ''.join(kana_parts)
    
    logger.debug(f"  kana conversion done: {kana}")
    
    # カタカナとひらがなのみを残す（記号や空白を除去）
    logger.debug(f"  filtering characters...")
    result = []
    for char in kana:
        # カタカナ（U+30A1-U+30F6）、ひらがな（U+3041-U+3096）、長音記号（U+30FC）のみを残す
        # 中黒（U+30FB）などの記号は除外
        if ('\u30A1' <= char <= '\u30F6') or ('\u3041' <= char <= '\u3096') or char == '\u30FC':
            result.append(char)
    
    result_str = ''.join(result)
    logger.debug(f"text_to_kana end: {text[:20]}... -> {result_str}")
    return result_str


def kana_to_vowels(kana: str) -> str:
    """
    カナ文字列を母音列に変換する関数
    
    Args:
        kana: カタカナまたはひらがなの文字列
        
    Returns:
        母音列の文字列 (例: "アイウエオ" -> "aiueo")
        ン(N)、ー(長音記号 :)、ッ(Q)は削除される
    """
    if not kana:
        return ""
    
    # jamorasepでsimple-ipa形式に変換
    parsed = jamorasep.parse(kana, output_format='simple-ipa')
    
    vowels = []
    for mora in parsed:
        if not mora:
            continue
        # 末尾が母音（N, Q, :は特殊な記号なので除外）
        last_char = mora[-1]
        if last_char not in ['N', 'Q', ':']:
            vowels.append(last_char)
    
    return "".join(vowels)


def get_next_word_predictions(
    context: str, 
    top_k: int = 10,
    model_name: str = "rinna/japanese-gpt2-medium",
    device: str | None = None,
) -> list[str]:
    """
    次単語予測の単語リストを得る関数（ローカルLLM使用）
    
    Args:
        context: 文脈となるテキスト
        top_k: 取得する予測単語の数
        model_name: 使用するHugging Faceモデル名
        device: 実行デバイス（None の場合は自動検出: cuda > mps > cpu）
        
    Returns:
        予測される次の単語のリスト（確率順）
    """
    # デバイスの決定
    if device is None:
        if torch.cuda.is_available():
            device = "cuda"
        elif torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"
    
    # モデルとトークナイザーの読み込み
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name)
    model.to(device)
    model.eval()
    
    # 入力をトークン化
    inputs = tokenizer(context, return_tensors="pt").to(device)
    
    # 次のトークンの確率分布を取得
    with torch.no_grad():
        outputs = model(**inputs)
        # 最後のトークン位置のlogitsを取得
        next_token_logits = outputs.logits[0, -1, :]
        
        # 確率に変換（softmax）
        probs = torch.softmax(next_token_logits, dim=-1)
        
        # top_k個の最も確率の高いトークンを取得
        top_probs, top_indices = torch.topk(probs, k=min(top_k * 3, len(probs)))
    
    # トークンをデコードして単語リストに変換
    words = []
    seen = set()
    
    for idx in top_indices:
        token_id = idx.item()
        token_text = tokenizer.decode([token_id])
        
        # 空白や特殊トークンをスキップ
        token_text = token_text.strip()
        if not token_text or token_text in seen:
            continue
        
        # 制御文字や特殊トークンをスキップ
        if token_text.startswith("<") and token_text.endswith(">"):
            continue
        
        seen.add(token_text)
        words.append(token_text)
        
        if len(words) >= top_k:
            break
    
    return words


def filter_words_by_vowel_pattern(
    words: list[str], target_vowel_pattern: str
) -> list[str]:
    """
    単語リストから指定された母音パターンに一致する単語をフィルタリングする関数
    
    Args:
        words: 候補単語のリスト
        target_vowel_pattern: 目標とする母音パターン (例: "aiueo")
        
    Returns:
        母音パターンが一致する単語のリスト
    """
    filtered = []
    for word in words:
        # テキストをカナに変換してから母音パターンを抽出
        kana = text_to_kana(word)
        vowels = kana_to_vowels(kana)
        
        # 母音パターンが一致するかチェック
        if vowels == target_vowel_pattern:
            filtered.append(word)
    
    return filtered


@dataclass
class BeamCandidate:
    """ビームサーチの候補を表すクラス"""
    
    text: str  # 現在の生成済みテキスト
    score: float  # 候補のスコア（確率の対数など）
    remaining_vowels: str  # まだ生成していない残りの母音パターン


def beam_search_vowel_matching(
    target_vowels: str,
    beam_width: int = 5,
    max_length: int = 100,
    model_name: str = "rinna/japanese-gpt2-medium",
    device: str | None = None,
    initial_text: str = "",
    context: str = "",
    max_candidates_per_beam: int = 200,  # 各ビームで探索する候補数を制限
) -> list[BeamCandidate]:
    """
    ビームサーチで母音パターンに一致する文章の候補を生成する関数
    
    Args:
        target_vowels: 目標とする母音パターン
        beam_width: ビーム幅（保持する候補数）
        max_length: 生成する最大文字数
        model_name: 使用するHugging Faceモデル名
        device: 実行デバイス（None の場合は自動検出）
        initial_text: 初期テキスト（出力の一部として母音パターンにカウントされる）
        context: 文脈テキスト（出力には含まれず、母音パターンにもカウントされない）
        max_candidates_per_beam: 各ビームで探索するトークン候補数
        
    Returns:
        スコアの高い順に並んだ候補のリスト
    """
    # デバイスの決定
    if device is None:
        if torch.cuda.is_available():
            device = "cuda"
        elif torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"
    
    # モデルとトークナイザーの読み込み
    logger.info(f"[1/4] Loading tokenizer: {model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    logger.info(f"[2/4] Loading model: {model_name}... (this may take a while)")
    model = AutoModelForCausalLM.from_pretrained(model_name)
    logger.info(f"[3/4] Moving model to {device}...")
    model.to(device)
    logger.info(f"[4/4] Setting model to eval mode...")
    model.eval()
    logger.info("✓ Model loaded successfully!\n")
    
    # 初期候補
    initial_kana = text_to_kana(initial_text)
    initial_vowels = kana_to_vowels(initial_kana)
    
    # 初期テキストの母音が目標と一致しているかチェック
    if not target_vowels.startswith(initial_vowels):
        raise ValueError(
            f"Initial text vowels '{initial_vowels}' do not match "
            f"target vowels prefix '{target_vowels[:len(initial_vowels)]}'"
        )
    
    remaining_vowels = target_vowels[len(initial_vowels):]
    beams = [BeamCandidate(text=initial_text, score=0.0, remaining_vowels=remaining_vowels)]
    completed = []
    
    # テキストから母音パターンへのキャッシュ
    vowel_cache = {}
    
    for step in range(max_length):
        if not beams:
            break
        
        logger.info(f"Step {step+1}/{max_length}: {len(beams)} beams, {len(completed)} completed")
        
        # 完了した候補が十分にある場合は早期終了
        if len(completed) >= beam_width * 2:
            logger.info(f"Early termination: {len(completed)} candidates completed")
            break
        
        all_candidates = []
        
        for beam_idx, beam in enumerate(beams):
            logger.debug(f"  Beam {beam_idx+1}/{len(beams)}: processing...")
            # 残りの母音がない場合は完了
            if not beam.remaining_vowels:
                completed.append(beam)
                continue
            
            # 現在のテキストから次のトークンを予測
            # contextとbeam.textを結合してLLMに入力
            logger.debug(f"  Tokenizing input...")
            input_text = context + beam.text
            if not input_text:
                # 完全に空の場合はBOSトークンを使用
                inputs = tokenizer("", return_tensors="pt").to(device)
            else:
                inputs = tokenizer(input_text, return_tensors="pt").to(device)
            
            logger.debug(f"  Running model inference...")
            with torch.no_grad():
                outputs = model(**inputs)
                next_token_logits = outputs.logits[0, -1, :]
                log_probs = torch.log_softmax(next_token_logits, dim=-1)
                
                # 候補数を制限して計算量を削減
                k = min(max_candidates_per_beam, len(log_probs))
                top_log_probs, top_indices = torch.topk(log_probs, k=k)
            logger.debug(f"  Model inference done. Checking {k} candidates...")
            
            # 母音が一致する候補を収集
            vowel_matched_candidates = []
            
            # 各候補トークンについて母音パターンをチェック
            for token_idx, (log_prob, token_idx_tensor) in enumerate(zip(top_log_probs, top_indices)):
                if token_idx % 10 == 0:
                    logger.debug(f"    Checking token {token_idx+1}/{k}...")
                token_id = token_idx_tensor.item()
                token_text = tokenizer.decode([token_id])
                
                # 制御文字や記号のみのトークンをスキップ
                if not token_text.strip():
                    continue
                
                # 記号のみのトークンをスキップ（母音を持たない文字）
                # ひらがな、カタカナ、漢字、英数字を含まないトークンは除外
                if not re.search(r'[ぁ-んァ-ヶー一-龠a-zA-Z0-9]', token_text):
                    continue
                
                # 新しいテキスト
                new_text = beam.text + token_text
                
                # キャッシュをチェック
                if new_text in vowel_cache:
                    new_vowels = vowel_cache[new_text]
                else:
                    # 新しいテキストの母音パターンを計算してキャッシュ
                    new_kana = text_to_kana(new_text)
                    new_vowels = kana_to_vowels(new_kana)
                    vowel_cache[new_text] = new_vowels
                
                # 初期テキストの母音を除いた新規生成部分の母音
                generated_vowels = new_vowels[len(initial_vowels):]
                
                # 目標母音パターン（残り部分）の接頭辞と一致するかチェック
                if remaining_vowels.startswith(generated_vowels):
                    # 残りの母音を計算
                    new_remaining = remaining_vowels[len(generated_vowels):]
                    
                    # 新しい候補を追加
                    new_score = beam.score + log_prob.item()
                    new_candidate = BeamCandidate(
                        text=new_text,
                        score=new_score,
                        remaining_vowels=new_remaining,
                    )
                    vowel_matched_candidates.append(new_candidate)
            
            # この時点で母音が一致する候補のみが vowel_matched_candidates に含まれる
            all_candidates.extend(vowel_matched_candidates)
            logger.debug(f"  Beam {beam_idx+1} done: found {len(vowel_matched_candidates)} matching candidates")
        
        logger.info(f"  Total candidates found: {len(all_candidates)}")
        
        # スコアの高い順にソートしてbeam_width個を保持
        # 注意: ここで各ビームから母音が一致する候補を収集し、
        # 全体でbeam_width個に絞り込んでいる
        if all_candidates:
            all_candidates.sort(key=lambda x: x.score, reverse=True)
            beams = all_candidates[:beam_width]
        else:
            # 候補が見つからなかった場合は終了（これ以上進めない）
            logger.warning(f"Step {step}: No matching candidates found. Terminating search.")
            break
    
    # 完了した候補とビームに残っている候補を統合
    all_results = completed + beams
    
    # スコアの高い順にソート
    all_results.sort(key=lambda x: x.score, reverse=True)
    
    return all_results


def convert_text_with_vowel_matching(
    text: str,
    prefix_text: str = "",
    beam_width: int = 5,
    max_candidates: int = 3,
    **kwargs,
) -> list[str]:
    """
    テキストを母音が同じ別の文章に変換する関数（複数候補を返す）
    
    Args:
        text: 変換元のテキスト（母音パターンの元となるテキスト）
        prefix_text: 生成の前提となるテキスト（このテキストの続きとして生成される）
        beam_width: ビームサーチのビーム幅
        max_candidates: 返す候補数
        **kwargs: その他のオプション引数
        
    Returns:
        母音が同じ別の文章のリスト（スコアの高い順）
        prefix_textが指定された場合でも、生成された部分のみを返す（prefix_textは含まない）
        
    Examples:
        >>> # 単純な母音マッチング
        >>> convert_text_with_vowel_matching("こんにちは")
        ['今日は', '困ります', ...]
        
        >>> # 前提テキストを使った生成
        >>> convert_text_with_vowel_matching("ありがとう", prefix_text="今日は")
        ['有り難う', '在り処を', ...]  # "今日は"は含まれない
    """
    pass
