"""Tests for llm_predictor module."""

import pytest
from jawords.llm_predictor import (
    kana_to_vowels,
    text_to_kana,
    get_next_word_predictions,
    filter_words_by_vowel_pattern,
    BeamCandidate,
    beam_search_vowel_matching,
    convert_text_with_vowel_matching,
)


class TestTextToKana:
    """Tests for text_to_kana function."""

    def test_hiragana_to_katakana(self):
        """ひらがなをカタカナに変換"""
        assert text_to_kana("あいうえお") == "アイウエオ"
        assert text_to_kana("かきくけこ") == "カキクケコ"
        assert text_to_kana("こんにちは") == "コンニチワ"

    def test_kanji_to_katakana(self):
        """漢字をカタカナ発音に変換"""
        assert text_to_kana("日本") == "ニホン"
        assert text_to_kana("東京") == "トーキョー"
        assert text_to_kana("自然言語処理") == "シゼンゲンゴショリ"

    def test_mixed_text(self):
        """漢字・ひらがな・カタカナ混在テキスト"""
        assert text_to_kana("今日はいい天気") == "キョーワイイテンキ"
        assert text_to_kana("機械学習") == "キカイガクシュー"
        assert text_to_kana("プログラミング言語") == "プログラミングゲンゴ"

    def test_already_katakana(self):
        """既にカタカナの場合はそのまま"""
        assert text_to_kana("カタカナ") == "カタカナ"
        assert text_to_kana("コンピュータ") == "コンピュータ"

    def test_empty_string(self):
        """空文字列のテスト"""
        assert text_to_kana("") == ""

    def test_numbers_and_symbols(self):
        """数字や記号を含むテキストも発音カナに変換"""
        assert text_to_kana("2024年") == "ニセンニジューヨネン"
        assert text_to_kana("AI技術") == "エーアイギジュツ"
        assert text_to_kana("3つ") == "ミッツ"

    def test_alphabet_to_katakana(self):
        """アルファベットを発音カナに変換"""
        # TODO: 単独のアルファベットも発音カナに変換できるようにする（A→エー、B→ビー）
        assert text_to_kana("A") == ""  # 現状：単独のアルファベットは全角文字として扱われカナにならない
        assert text_to_kana("B") == ""  # 現状：単独のアルファベットは全角文字として扱われカナにならない
        assert text_to_kana("AI") == "エーアイ"
        assert text_to_kana("CPU") == "シーピーユー"
        assert text_to_kana("USB") == "ユーエスビー"

    def test_numbers_to_katakana(self):
        """数字を発音カナに変換"""
        assert text_to_kana("1") == "イチ"
        assert text_to_kana("10") == "ジュー"
        assert text_to_kana("100") == "ヒャク"
        assert text_to_kana("2024") == "ニセンニジューヨン"

    def test_symbols_ignored(self):
        """記号は発音しない（削除される）"""
        assert text_to_kana("こんにちは！") == "コンニチワ"
        assert text_to_kana("あ、い、う") == "アイウ"
        assert text_to_kana("テスト。") == "テスト"
        assert text_to_kana("日本（にほん）") == "ニホンニホン"
        assert text_to_kana("「引用」") == "インヨー"
        assert text_to_kana("AI・機械学習") == "エーアイキカイガクシュー"
        assert text_to_kana("100%") == "ヒャクパーセント"
        assert text_to_kana("test@example.com") == "テストエグザンプルコム"


class TestKanaToVowels:
    """Tests for kana_to_vowels function."""

    def test_basic_vowels(self):
        """基本的な母音の変換をテスト"""
        assert kana_to_vowels("アイウエオ") == "aiueo"
        assert kana_to_vowels("カキクケコ") == "aiueo"
        assert kana_to_vowels("サシスセソ") == "aiueo"
        assert kana_to_vowels("タチツテト") == "aiueo"
        assert kana_to_vowels("ナニヌネノ") == "aiueo"

    def test_long_vowels(self):
        """長音記号(ー)は削除されるテスト"""
        assert kana_to_vowels("コーヒー") == "oi"  # コ→o, ヒ→i, ー→削除
        assert kana_to_vowels("ラーメン") == "ae"  # ラ→a, メ→e, ー,ン→削除
        assert kana_to_vowels("スーパー") == "ua"  # ス→u, パ→a, ー→削除

    def test_small_tsu(self):
        """促音(小さいツ・ッ)は削除されるテスト"""
        assert kana_to_vowels("ロッカー") == "oa"  # ロ→o, カ→a, ッ,ー→削除
        assert kana_to_vowels("サッカー") == "aa"  # サ→a, カ→a, ッ,ー→削除
        assert kana_to_vowels("ベッド") == "eo"  # ベ→e, ド→o, ッ→削除

    def test_small_ya_yu_yo(self):
        """拗音(小さいヤ・ユ・ヨ)のテスト"""
        assert kana_to_vowels("キャキュキョ") == "auo"  # キャ→a, キュ→u, キョ→o
        assert kana_to_vowels("シャシュショ") == "auo"  # シャ→a, シュ→u, ショ→o
        assert kana_to_vowels("チャチュチョ") == "auo"  # チャ→a, チュ→u, チョ→o

    def test_n_sound(self):
        """撥音(ン)は削除されるテスト"""
        assert kana_to_vowels("サン") == "a"  # サ→a, ン→削除
        assert kana_to_vowels("コンピューター") == "oua"  # コ→o, ピュ→u, タ→a, ン,ー→削除
        assert kana_to_vowels("ニホン") == "io"  # ニ→i, ホ→o, ン→削除

    def test_empty_string(self):
        """空文字列のテスト"""
        assert kana_to_vowels("") == ""

    def test_real_words(self):
        """実際の単語でのテスト(ン・ー・ッは削除される)"""
        assert kana_to_vowels("カタカナ") == "aaaa"
        assert kana_to_vowels("コンピュータ") == "oua"  # コ→o, ピュ→u, タ→a, ン→削除
        assert kana_to_vowels("プログラム") == "uouau"  # プ→u, ロ→o, グ→u, ラ→a, ム→u


class TestGetNextWordPredictions:
    """Tests for get_next_word_predictions function."""

    def test_basic_prediction(self):
        """基本的な次単語予測"""
        predictions = get_next_word_predictions("今日は")
        assert isinstance(predictions, list)
        assert len(predictions) > 0
        assert all(isinstance(word, str) for word in predictions)

    def test_with_top_k(self):
        """top_kパラメータの指定"""
        predictions = get_next_word_predictions("機械学習は", top_k=5)
        assert len(predictions) <= 5

    def test_empty_context(self):
        """空文字列のコンテキスト"""
        predictions = get_next_word_predictions("")
        assert isinstance(predictions, list)

    def test_long_context(self):
        """長いコンテキスト"""
        context = "自然言語処理は人工知能の重要な分野であり、"
        predictions = get_next_word_predictions(context, top_k=10)
        assert len(predictions) <= 10


class TestFilterWordsByVowelPattern:
    """Tests for filter_words_by_vowel_pattern function."""

    def test_exact_match(self):
        """完全一致する単語のフィルタリング"""
        words = ["サクラ", "タカラ", "マクラ", "ミカン"]
        # サクラ -> aua, タカラ -> aaa, マクラ -> aua, ミカン -> ia
        filtered = filter_words_by_vowel_pattern(words, "aaa")
        assert filtered == ["タカラ"]

    def test_no_match(self):
        """一致する単語がない場合"""
        words = ["アイウ", "カキク", "サシス"]
        filtered = filter_words_by_vowel_pattern(words, "ooo")
        assert len(filtered) == 0

    def test_empty_list(self):
        """空のリスト"""
        filtered = filter_words_by_vowel_pattern([], "aiu")
        assert filtered == []

    def test_multiple_matches(self):
        """複数の一致"""
        words = ["カサ", "タナ", "ハマ", "ヤマ"]
        # すべて aa パターン
        filtered = filter_words_by_vowel_pattern(words, "aa")
        assert set(filtered) == {"カサ", "タナ", "ハマ", "ヤマ"}


class TestBeamCandidate:
    """Tests for BeamCandidate dataclass."""

    def test_creation(self):
        """BeamCandidateの作成"""
        candidate = BeamCandidate(
            text="今日は",
            score=-2.5,
            remaining_vowels="aiueo"
        )
        assert candidate.text == "今日は"
        assert candidate.score == -2.5
        assert candidate.remaining_vowels == "aiueo"

    def test_comparison(self):
        """BeamCandidateの比較"""
        candidate1 = BeamCandidate("テスト", -1.0, "aiu")
        candidate2 = BeamCandidate("テスト", -1.0, "aiu")
        assert candidate1 == candidate2


class TestBeamSearchVowelMatching:
    """Tests for beam_search_vowel_matching function."""

    def test_basic_search(self):
        """基本的なビームサーチ"""
        candidates = beam_search_vowel_matching("aiueo", beam_width=3)
        assert isinstance(candidates, list)
        assert all(isinstance(c, BeamCandidate) for c in candidates)

    def test_beam_width(self):
        """ビーム幅の制限"""
        candidates = beam_search_vowel_matching("aaa", beam_width=5)
        assert len(candidates) <= 5

    def test_empty_vowels(self):
        """空の母音パターン"""
        candidates = beam_search_vowel_matching("", beam_width=3)
        assert isinstance(candidates, list)

    def test_score_ordering(self):
        """スコアの降順に並んでいることを確認"""
        candidates = beam_search_vowel_matching("aiueo", beam_width=5)
        if len(candidates) > 1:
            scores = [c.score for c in candidates]
            assert scores == sorted(scores, reverse=True)


class TestConvertTextWithVowelMatching:
    """Tests for convert_text_with_vowel_matching function."""

    def test_basic_conversion(self):
        """基本的な変換"""
        results = convert_text_with_vowel_matching("こんにちは")
        assert isinstance(results, list)
        assert len(results) > 0
        assert all(isinstance(text, str) for text in results)

    def test_max_candidates(self):
        """候補数の制限"""
        results = convert_text_with_vowel_matching(
            "ありがとう",
            max_candidates=3
        )
        assert len(results) <= 3

    def test_beam_width_parameter(self):
        """ビーム幅パラメータ"""
        results = convert_text_with_vowel_matching(
            "おはよう",
            beam_width=10,
            max_candidates=5
        )
        assert len(results) <= 5

    def test_vowel_preservation(self):
        """母音パターンが保存されることを確認"""
        original_text = "テスト"
        results = convert_text_with_vowel_matching(original_text)
        
        # 元のテキストの母音パターンを取得
        original_kana = text_to_kana(original_text)
        original_vowels = kana_to_vowels(original_kana)
        
        # 各結果の母音パターンが元と一致することを確認
        for result in results:
            result_kana = text_to_kana(result)
            result_vowels = kana_to_vowels(result_kana)
            assert result_vowels == original_vowels

    def test_with_prefix_text(self):
        """前提テキストを使った生成"""
        results = convert_text_with_vowel_matching(
            text="マルコポロリ",
            prefix_text="むかしむかし、"
        )
        
        # 結果に「あるところに」が含まれることを確認
        # マルコポロリ -> auoooi
        # あるところに -> auoooi
        assert "あるところに" in results



