# jawords

UniDic の lex.csv から名詞を抽出し、指定語と編集距離が近い語を検索・比較するツールです。

## セットアップ

1. UniDic (例: `unidic-cwj-2025`) を展開し、`unidic_dict/lex.csv` を配置します。
2. 名詞リストを作成します。

```bash
uv run python extract_nouns.py
```

3. 依存関係は `pyproject.toml` に記載済みなので、`uv run` で自動解決されます。

## 使い方

ターゲット語（カタカナの発音表記）を指定して、愚直法（全件で編集距離）と Jaccard 係数で 1,000 件に絞ってから編集距離を計算する手法を比較します。発音列は `jamorasep` でモーラ分解してから距離・Jaccard を算出し、`nouns.csv` を読み込む段階で各名詞のモーラ列をキャッシュします。

```bash
uv run python main.py トーキョー --top 100 --preview 5 --filter-size 1000
```

- `--top`: 出力に含める件数（デフォルト: 100）
- `--preview`: 表示行数（デフォルト: 10）
- `--filter-size`: Jaccard で残す候補数（デフォルト: 1000）

## サンプル結果

| ターゲット (カタカナ) | 愚直法時間 (s) | Jaccard法時間 (s) | 共通件数/Top100 |
|-----------------------|----------------|--------------------|-----------------|
| トーキョー            | 0.768          | 0.149              | 42 (42.9%)      |
| ジンコウチノウ        | 0.756          | 0.168              | 73 (76.8%)      |

※ 計測環境: macOS, Python 3.12, UniDic 約 33 万語。`uv run` で実行。

### 出力例（ターゲット: トーキョー）

```
辞書件数: 327910 / 対象語: トーキョー

[愚直 (全件で編集距離)]
		計算時間: 0.768 秒
	トップ100件中 上位5件を表示
			1. dist=0  jaccard=0.000 surface=とうきょう pronunciation=トーキョー id=25936
			2. dist=0  jaccard=0.000 surface=とーきょー pronunciation=トーキョー id=25936
			3. dist=0  jaccard=0.000 surface=トウキョウ pronunciation=トーキョー id=25936
			4. dist=0  jaccard=0.000 surface=トウキョー pronunciation=トーキョー id=25936
			5. dist=0  jaccard=0.000 surface=トーキョオ pronunciation=トーキョー id=25936

[Jaccardフィルタ→編集距離 (候補1000件)]
	計算時間: 0.149 秒
	トップ100件中 上位5件を表示
			1. dist=0  jaccard=1.000 surface=とうきょう pronunciation=トーキョー id=25936
			2. dist=0  jaccard=1.000 surface=とーきょー pronunciation=トーキョー id=25936
			3. dist=0  jaccard=1.000 surface=トウキョウ pronunciation=トーキョー id=25936
			4. dist=0  jaccard=1.000 surface=トウキョー pronunciation=トーキョー id=25936
			5. dist=0  jaccard=1.000 surface=トーキョオ pronunciation=トーキョー id=25936

モーラ列を `nouns.csv` ロード時に保持するため、両方式とも 1 秒未満で完了します。


## TODO / 今後の改善案

- Jaccard のほかに trigram など別の軽量フィルタを検証
