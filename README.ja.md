# claude-code-use-edit-tools

[English](README.md)

Claude Code が Bash でファイルを書こうとしたら、Write / Edit ツールでやり直させる hook です。

## 使い方

Claude Code で次の 2 行を実行します。

```text
/plugin marketplace add tomada1114/claude-code-use-edit-tools
/plugin install use-edit-tools@use-edit-tools
```

これだけです。次のセッションから効き、設定は要りません。`python3` があれば動きます。

## 何をするか

次のような Bash コマンドを止めて、Write か Edit でやり直すよう Claude に伝えます。

```bash
python3 - <<'EOF'
from pathlib import Path
p = Path("src/app.py")
p.write_text(p.read_text().replace("old", "new"))
EOF
```

ほかに `cat > file <<EOF`、`sed -i`、`tee file`、ファイルに書き込むインラインの Node・Ruby・Perl も止めます。スクリプトファイルの実行（`python3 script.py`）や普通のリダイレクト（`cmd > out.log`）はそのまま通します。

## なぜ作ったか

Write と Edit は確認なしで許可しているのに、auto mode の Claude はインラインの Python でファイルを編集することが多く、そのたびに承認待ちで止まっていました。普段の編集を Write / Edit に寄せて、作業を止めずに進めるためにこの hook を作りました。

スクリプトでの編集が悪いわけではなく、多数のファイルに同じ変更を入れるときはそのほうが向いています。その場合は、スクリプトをファイルに保存して実行するよう Claude に伝えます。

## アンインストール

```text
/plugin uninstall use-edit-tools
```

<details>
<summary>プラグインを使わずに入れる</summary>

```bash
mkdir -p ~/.claude/hooks
curl -fsSL https://raw.githubusercontent.com/tomada1114/claude-code-use-edit-tools/main/hooks/use-edit-tools.py -o ~/.claude/hooks/use-edit-tools.py
```

`~/.claude/settings.json` の `hooks.PreToolUse` に次を足します。

```json
{ "matcher": "Bash", "hooks": [ { "type": "command", "command": "python3 \"$HOME/.claude/hooks/use-edit-tools.py\"" } ] }
```

</details>

## ライセンス

[MIT](LICENSE)
