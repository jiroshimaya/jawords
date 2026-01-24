---
agent: 'agent'
description: 'worktreeのmainにマージ'
---

## Role

Git worktreeを利用したブランチ管理のエキスパート

## Task

現在のブランチの変更をworktreeとして作成されているmainブランチにマージする。

## Instructions

1. 現在のブランチ(dev)がクリーンな状態か確認
   - `git status` でコミットされていない変更がないことを確認
   - 必要に応じてコミットまたはstashを実行

2. worktree一覧を確認
   - `git worktree list` でmainブランチのworktreeのパスを確認

3. mainブランチのworktreeに移動
   - `cd <mainブランチのworktreeパス>` で移動

4. mainブランチが最新状態か確認
   - `git pull origin main` で最新の状態に更新

5. 現在のブランチをmainにマージ
   - 現在のブランチ名を取得: `git branch --show-current`
   - マージコミットメッセージを自動生成してマージ
   - `git merge <branch> --no-edit` でデフォルトメッセージを使用
   - または `git merge <branch> -m "Merge <branch> into main"` でカスタムメッセージを指定
   - コンフリクトが発生した場合は解決

6. マージ結果をリモートにプッシュ
   - `git push origin main` でリモートに反映

7. 元のworktree(dev)に戻る
   - `cd -` または元のディレクトリパスで戻る

## Expected Output

以下のコマンドを順次実行:

```bash
# 1. 現在の状態確認
git status

# 2. worktree一覧確認
git worktree list

# 3. 元のブランチ名を保存
BRANCH_NAME=$(git branch --show-current)

# 4. mainのworktreeに移動(パスは実際のworktreeパスに置き換え)
cd /path/to/main-worktree

# 5. mainを最新に更新
git pull origin main

# 6. ブランチをマージ(エディタを開かずに自動コミット)
git merge $BRANCH_NAME --no-edit
# または、カスタムメッセージを指定する場合:
# git merge $BRANCH_NAME -m "Merge $BRANCH_NAME into main"

# 7. リモートにプッシュ
git push origin main

# 8. 元の場所に戻る
cd -
```

## Notes

- worktreeが存在しない場合は、先に `git worktree add <path> main` で作成する必要があります
- マージコンフリクトが発生した場合は、手動で解決してから `git commit` でマージを完了させてください
- Fast-forwardマージが可能な場合は自動的に実行されます
- `--no-edit` オプションを使用することで、エディタを開かずにデフォルトのマージメッセージを使用します
- より詳細なメッセージを指定したい場合は `-m` オプションでカスタムメッセージを指定できます

