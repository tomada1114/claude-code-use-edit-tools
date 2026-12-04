# claude-code-use-edit-tools

[English](README.md)

Bash 経由のファイル書き込みを、Write / Edit ツールでやり直させる Claude Code の hook です。

## なぜ作ったか

auto mode の Claude Code は、ときどき次のようなコマンドでファイルを作ったり書き換えたりします。

```bash
python3 - <<'EOF'
from pathlib import Path
p = Path("src/app.py")
p.write_text(p.read_text().replace("old", "new"))
EOF
```

私は Write と Edit を確認なしで許可していますが、auto mode ではこの手のコマンドが承認待ちで止まることが多く、そのたびにセッションが私の操作を待つことになりました。普段の編集は Write / Edit で行わせて、作業を止めずに進めるためにこの hook を作りました。

スクリプトでファイルを編集すること自体は悪くありません。多数のファイルに同じ変更を入れるときなど、そのほうが向いている場面もあります。この hook はスクリプトを禁じるものではなく、その場限りのインラインの書き込みだけを止めます（[一括変更](#一括変更) を参照）。

## 何をするか

Bash コマンドが実行される前に、hook がコマンドを読みます。次のいずれかの方法でファイルに書き込むコマンドなら止めて、Write か Edit を使うよう Claude に伝えます。Claude はそれを受けて、そのツールでやり直します。

| 止めるもの | 例 |
| --- | --- |
| ファイルへリダイレクトした heredoc | `cat > notes.md <<'EOF'` |
| ファイルに書き込むインラインの Python | `python3 -c "open('a', 'w')..."`、`write_text` を含む `python3 - <<'EOF'` |
| ファイルに書き込むインラインの Node・Bun・Deno・Ruby・Perl | `node -e "fs.writeFileSync(...)"`、`ruby -e "File.write(...)"` |
| `tee` でのファイル書き込み | `echo x \| tee notes.md` |
| インプレース編集 | `sed -i`、`perl -pi -e` |

次のものはそのまま通します。

- スクリプトファイルの実行: `python3 scripts/migrate.py`、`node build.js`
- 普通のリダイレクト: `echo x > out.txt`、`npm test > out.log 2>&1`
- ファイルの読み込み、標準出力・標準エラーへの書き込み
- ファイルではなくコマンドに渡す heredoc（コミットメッセージや `--body-file -` など）
- 引用符の中に現れるだけの文字列（`sed -i` に触れたコミットメッセージなど）

判定はコマンドの文字列に対するヒューリスティックです。あらゆる書き込み方法を見抜けるわけではなく、書き込まないコマンドをまれに止めることもあります。hook 自体がエラーになったときは、コマンドはそのまま実行されます。

## インストール

Claude Code で次の 2 つのコマンドを実行します。

```text
/plugin marketplace add tomada1114/claude-code-use-edit-tools
/plugin install use-edit-tools@use-edit-tools
```

次のセッションから有効になります。設定項目はありません。`PATH` に `python3` があれば動き、追加のパッケージは要りません。

止めたいときは `/plugin disable use-edit-tools`、外すときは `/plugin uninstall use-edit-tools` を実行します。

### プラグインを使わずに入れる

スクリプトを保存します。

```bash
mkdir -p ~/.claude/hooks
curl -fsSL https://raw.githubusercontent.com/tomada1114/claude-code-use-edit-tools/main/hooks/use-edit-tools.py -o ~/.claude/hooks/use-edit-tools.py
```

`~/.claude/settings.json` の `hooks.PreToolUse` 配列に、既存の項目を残したまま次の項目を足します。

```json
{
  "matcher": "Bash",
  "hooks": [
    { "type": "command", "command": "python3 \"$HOME/.claude/hooks/use-edit-tools.py\"", "timeout": 10 }
  ]
}
```

## 一括変更

多数のファイルに同じ変更を入れるときは、スクリプトのほうが向いています。hook の差し戻しメッセージは、そのやり方も Claude に伝えます。Write でスクリプトをファイルに保存し、そのファイルを実行する（`python3 rename_imports.py`）という流れです。スクリプトファイルの実行は止めません。

## テスト

```bash
python3 -m unittest discover -s tests
```

## ライセンス

[MIT](LICENSE)
