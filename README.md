# claude-code-use-edit-tools

[日本語](README.ja.md)

A Claude Code hook that sends file writes made through Bash back to the Write and Edit tools.

## Why

In auto mode, Claude Code sometimes creates or edits files with a command like this:

```bash
python3 - <<'EOF'
from pathlib import Path
p = Path("src/app.py")
p.write_text(p.read_text().replace("old", "new"))
EOF
```

I allow the Write and Edit tools without asking, but commands like this one kept stopping for approval in auto mode, and the session sat waiting for me. I made this hook so that everyday edits go through Write and Edit and the session keeps moving.

Editing files with a script is not wrong. It is the right tool for some jobs, such as the same change across many files. This hook does not forbid scripts; it only stops the inline, one-off kind (see [Bulk changes](#bulk-changes)).

## What it does

Before each Bash command runs, the hook reads the command. If the command writes a file in one of the ways below, the hook stops it and tells Claude to use Write or Edit instead. Claude then retries with those tools.

| Stopped | Example |
| --- | --- |
| A heredoc redirected into a file | `cat > notes.md <<'EOF'` |
| Inline Python that writes a file | `python3 -c "open('a', 'w')..."`, `python3 - <<'EOF'` with `write_text` |
| Inline Node, Bun, Deno, Ruby or Perl that writes a file | `node -e "fs.writeFileSync(...)"`, `ruby -e "File.write(...)"` |
| `tee` into a file | `echo x \| tee notes.md` |
| In-place edits | `sed -i`, `perl -pi -e` |

These pass through untouched:

- Running a script file: `python3 scripts/migrate.py`, `node build.js`
- Ordinary redirects: `echo x > out.txt`, `npm test > out.log 2>&1`
- Reading files, and writing to stdout or stderr
- Heredocs that feed a command instead of a file, such as a commit message or `--body-file -`
- Patterns that only appear inside quoted text, such as a commit message that mentions `sed -i`

The check is a heuristic over the command text. It cannot see every way to write a file, and it may now and then stop a command that does not write one. If the hook itself fails, the command runs as usual.

## Install

Run these two commands in Claude Code:

```text
/plugin marketplace add tomada1114/claude-code-use-edit-tools
/plugin install use-edit-tools@use-edit-tools
```

It takes effect in the next session. There is nothing to configure. It needs `python3` on your `PATH` and no other packages.

To turn it off, run `/plugin disable use-edit-tools`. To remove it, run `/plugin uninstall use-edit-tools`.

### Without the plugin system

Save the script:

```bash
mkdir -p ~/.claude/hooks
curl -fsSL https://raw.githubusercontent.com/tomada1114/claude-code-use-edit-tools/main/hooks/use-edit-tools.py -o ~/.claude/hooks/use-edit-tools.py
```

Then add this entry to the `hooks.PreToolUse` array in `~/.claude/settings.json`, keeping the entries already there:

```json
{
  "matcher": "Bash",
  "hooks": [
    { "type": "command", "command": "python3 \"$HOME/.claude/hooks/use-edit-tools.py\"", "timeout": 10 }
  ]
}
```

## Bulk changes

When the same change has to go into many files, a script is the better tool. The hook's message tells Claude how to do that: save the script to a file with Write, then run the file (`python3 rename_imports.py`). Running a script file is never stopped.

## Tests

```bash
python3 -m unittest discover -s tests
```

## License

[MIT](LICENSE)
