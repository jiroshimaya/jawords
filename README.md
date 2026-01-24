# jawords

UniDic の lex.csv から名詞を抽出し、`kanasim` のカナ距離（重み付きレーベンシュタイン距離）で指定語に近い語を検索・比較するツールです。

## セットアップ

1. UniDic (例: `unidic-cwj-2025`) を展開し、`unidic_dict/lex.csv` を配置します。
2. 名詞リストを作成します。

```bash
uv run python extract_nouns.py
```

3. 依存関係は `pyproject.toml` に記載済みなので、`uv run` で自動解決されます。

## 使い方

ターゲット語（カタカナの発音表記）を指定して、全語彙とのカナ編集距離を計算し上位語を取得します。発音列は `jamorasep` でモーラ分解をフォールバックにしつつ正規化して `kanasim` に渡し、撥音・促音・長音のコスト差も考慮したカスタム加重レーベンシュタイン距離を利用します。

```bash
uv run python main.py トーキョー --top 100 --preview 5
```

- `--top`: 出力に含める件数（デフォルト: 100）
- `--preview`: 表示行数（デフォルト: 10）

## セマンティックフィルタでの候補絞り込み

UniDic から抽出した `nouns.csv` を LangChain の `FAISS` ベクトルストアに格納し、OpenAI Embeddings（既定: `text-embedding-3-small`）で計算したベクトル類似度に基づいて候補を絞り込みます。語彙ごとの `surface` / `pronunciation` / `id` はすべてメタデータとして保存されるため、検索結果から必要な情報を即座に参照できます。`OPENAI_API_KEY` を環境変数で渡すか、`--openai-api-key` で明示的に指定してください。

```bash
uv run python semantic_filter.py トーキョー --threshold 0.6 --top 50 --preview 10
```

- `--embedding-model`: OpenAI Embeddings のモデル名（既定: `text-embedding-3-small`）
- `--openai-api-key`: OpenAI API キー。省略時は環境変数 `OPENAI_API_KEY` を利用します。
- `--openai-base-url`: OpenAI 互換エンドポイントを指定する場合に利用します（Azure OpenAI など）。
- `--threshold`: 類似度しきい値 (0.0〜1.0)。指定しない場合は単純に上位 `--top` を返します。
- `--top`: 取得する上位件数（既定: 10）。`--threshold` と併用すると、しきい値を満たした上位 *k* 件が返ります。
- `--preview`: 標準出力で表示する件数。
- `--store-path`: LangChain/FAISS のインデックスを保存/読み込みするディレクトリ。`index.faiss` と `index.pkl` が作成されます。
- `--save-store`: CSV からベクトル化した結果を `--store-path` に永続化。
- `--load-store`: 既存の `--store-path` を読み込み、再ベクトル化をスキップ（ターゲット語の埋め込みには引き続きモデルが必要）。

ベクトル化した語彙をフィルタリングした後に `main.py` の編集距離探索へ流用することで、探索対象を大幅に減らすことができます。

## ローカルLLMによる母音マッチング生成 🆕

指定した日本語の単語や文章と母音パターンが一致する自然な日本語をローカルLLMとビームサーチを使って生成する機能です。言葉遊び、韻を踏む表現、しりとりなどに活用できます。

```bash
# 基本的な使い方
uv run python generate_vowel_matched.py "さくら"

# ビーム幅を増やしてより多くの候補を探索
uv run python generate_vowel_matched.py "いよいよ" --beam-width 30

# より長い生成
uv run python generate_vowel_matched.py "こんにちは" --max-length 30
```

### 使用例

```bash
$ uv run python generate_vowel_matched.py "さくら"

Target: さくら
Target vowel pattern: aua

Using device: mps
Target vowel pattern: aua (length: 3)
Loading model: rinna/japanese-gpt2-medium...
Starting beam search (beam_width=10, max_length=20)...

Completed! Found 6 exact matches out of 6 results.

============================================================
Exact matches (6):
============================================================
 1. さすが
    └─ vowels: aua | score: 1.834
 2. かぐや
    └─ vowels: aua | score: 1.728
 3. あすか
    └─ vowels: aua | score: 1.313
 4. あすな
    └─ vowels: aua | score: 1.017
 5. はるな
    └─ vowels: aua | score: 0.942
 6. ますが
    └─ vowels: aua | score: 0.780
```

```bash
$ uv run python generate_vowel_matched.py "ジンコーチノー" --beam-width 30

Target: ジンコーチノー
Target vowel pattern: ioio

============================================================
Exact matches (4):
============================================================
 1. いよいよ
    └─ vowels: ioio | score: 1.821
 2. にこにこ
    └─ vowels: ioio | score: 1.785
 3. みのりの
    └─ vowels: ioio | score: 1.140
```

**特徴**:
- ローカルで動作（API不要）
- ビームサーチで効率的に探索
- 母音制約を満たしながら自然な日本語を生成
- GPU/MPS対応で高速動作

## サンプル結果

| ターゲット (カタカナ) | 探索時間 (s) |
|-----------------------|----------------|
| トーキョー            | 0.768          |
| ジンコウチノウ        | 0.756          |

※ 計測環境: macOS, Python 3.12, UniDic 約 33 万語。`uv run` で実行。

### 出力例（ターゲット: トーキョー）

```
辞書件数: 327910 / 対象語: トーキョー

[愚直 (全件で編集距離)]
		計算時間: 0.768 秒
	トップ100件中 上位5件を表示
		1. dist=0.000  surface=とうきょう pronunciation=トーキョー id=25936
		2. dist=0.000  surface=とーきょー pronunciation=トーキョー id=25936
		3. dist=0.000  surface=トウキョウ pronunciation=トーキョー id=25936
		4. dist=0.000  surface=トウキョー pronunciation=トーキョー id=25936
		5. dist=0.000  surface=トーキョオ pronunciation=トーキョー id=25936

発音正規化は距離計算時にオンデマンドで行いますが、 1 秒未満で完了します。

