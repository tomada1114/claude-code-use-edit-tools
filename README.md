# claude-code-use-edit-tools

[日本語](README.ja.md)

When Claude Code tries to write files through Bash, this hook makes it use the Write and Edit tools instead.

## Install

Run in Claude Code:

```text
/plugin marketplace add tomada1114/claude-code-use-edit-tools
/plugin install use-edit-tools@use-edit-tools
```

That's it. It works from the next session, with nothing to configure. Requires `python3`.

## What it does

It stops Bash commands like these and tells Claude to redo the change with Write or Edit:

```bash
python3 - <<'EOF'
from pathlib import Path
p = Path("src/app.py")
p.write_text(p.read_text().replace("old", "new"))
EOF
```

It also catches `cat > file <<EOF`, `sed -i`, `tee file`, and inline Node, Ruby or Perl that writes files. Running a script file (`python3 script.py`) and ordinary redirects (`cmd > out.log`) are left alone.

## Why

I allow Write and Edit without asking, but in auto mode Claude often edited files with inline Python instead, and those commands kept stopping for approval. This hook keeps everyday edits on Write and Edit so the session keeps moving.

Editing with a script is not wrong, and for the same change across many files it is the better choice. In that case Claude is told to save the script to a file and run it.

## Uninstall

```text
/plugin uninstall use-edit-tools
```

<details>
<summary>Install without the plugin system</summary>

```bash
mkdir -p ~/.claude/hooks
curl -fsSL https://raw.githubusercontent.com/tomada1114/claude-code-use-edit-tools/main/hooks/use-edit-tools.py -o ~/.claude/hooks/use-edit-tools.py
```

Then add this to `hooks.PreToolUse` in `~/.claude/settings.json`:

```json
{ "matcher": "Bash", "hooks": [ { "type": "command", "command": "python3 \"$HOME/.claude/hooks/use-edit-tools.py\"" } ] }
```

</details>

## License

[MIT](LICENSE)
