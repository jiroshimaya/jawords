---
description: 'mainの変更を現在のブランチに取り込む'
---

## Role

Git worktreeを利用したブランチ管理のエキスパート

## Task

worktreeとして作成されているmainブランチの最新変更を、現在のブランチに取り込む（マージまたはリベース）。

## Instructions

1. 現在のブランチがクリーンな状態か確認
   - `git status` でコミットされていない変更がないことを確認
   - 必要に応じてコミットまたはstashを実行

2. worktree一覧を確認
   - `git worktree list` でmainブランチのworktreeのパスを確認

3. mainブランチのworktreeに移動して最新化
   - `cd <mainブランチのworktreeパス>` で移動
   - `git pull origin main` でmainを最新に更新

4. 元のブランチのworktreeに戻る
   - `cd -` で戻る

5. mainの変更を現在のブランチに取り込む
   - **マージ方式**: `git merge main --no-edit` でmainの変更をマージ
   - **リベース方式**: `git rebase main` でmainの上に現在のブランチの変更を再適用
   - コンフリクトが発生した場合は解決

6. リモートにプッシュ（オプション）
   - マージの場合: `git push origin <current-branch>`
   - リベースの場合: `git push origin <current-branch> --force-with-lease`（履歴を書き換えるため）

## Expected Output

### マージ方式（推奨：履歴を保持）

```bash
# 1. 現在の状態確認
git status

# 2. worktree一覧確認
git worktree list

# 3. ブランチ名を保存
BRANCH_NAME=$(git branch --show-current)

# 4. mainのworktreeに移動
cd /path/to/main-worktree

# 5. mainを最新に更新
git pull origin main

# 6. 元のブランチに戻る
cd -

# 7. mainの変更をマージ
git merge main --no-edit

# 8. リモートにプッシュ
git push origin $BRANCH_NAME
```

### リベース方式（履歴をクリーンに保ちたい場合）

```bash
# 1. 現在の状態確認
git status

# 2. worktree一覧確認
git worktree list

# 3. ブランチ名を保存
BRANCH_NAME=$(git branch --show-current)

# 4. mainのworktreeに移動
cd /path/to/main-worktree

# 5. mainを最新に更新
git pull origin main

# 6. 元のブランチに戻る
cd -

# 7. mainの上にリベース
git rebase main

# 8. リモートにプッシュ（履歴を書き換えるため --force-with-lease を使用）
git push origin $BRANCH_NAME --force-with-lease
```

## Notes

- **マージ方式**は履歴を保持し、安全で元に戻しやすい方法です（推奨）
- **リベース方式**は履歴を一直線に保ち、きれいなコミット履歴を維持できますが、既にプッシュ済みの場合は force push が必要です
- コンフリクトが発生した場合:
  - マージ: 解決後 `git commit` で完了
  - リベース: 解決後 `git rebase --continue` で継続、`git rebase --abort` で中止
- `--force-with-lease` は `--force` より安全で、リモートに他の人の変更がある場合はプッシュを拒否します
- 共有ブランチの場合はリベースよりマージを推奨します
