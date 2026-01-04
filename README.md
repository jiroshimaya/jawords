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

