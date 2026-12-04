#!/usr/bin/env python3
"""PreToolUse hook for Bash: send file writes back to the Write and Edit tools.

Claude Code sometimes creates or edits files through Bash: a heredoc
redirected into a file, inline Python/Node/Ruby/Perl code that opens a
file for writing, `tee`, or `sed -i` / `perl -i`. In auto mode such a
command often stops for approval even when Write and Edit are allowed.
This hook denies those commands (exit code 2) and tells Claude to use
Write or Edit instead.

It is a heuristic over the command text. Running a script file
(`python3 script.py`) and ordinary output redirects (`cmd > out.log`)
are left alone. Any error in the hook itself lets the command through.
"""
import json
import re
import sys

HEREDOC_START = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][\w.-]*)\1")
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")
# A redirect into a file. 2>/dev/null, >&2, &>... and >(...) do not count.
FILE_REDIRECT = re.compile(r"(?<![0-9&>])>>?(?![&(])\s*(?!/dev/)[^\s|;&<>()]")
SEGMENT_SPLIT = re.compile(r"\|\|?|&&|;|\n|&")
# A redirection operator with its target word, so the target is not taken
# for a script path: <<'EOF', << EOF, <<< "...", 2>&1, > /dev/null, < in.txt
REDIRECTION = re.compile(r"\d*(?:<<<|<<-?|&>>?|>>|>&|<&|[<>])\s*(?:''|[^\s|;&<>()]+)?")

INTERPRETERS = {
    # name pattern: flag that takes inline code
    "python": (re.compile(r"^python(?:3(?:\.\d+)?)?$"), re.compile(r"^-[A-Za-z]*c$")),
    "node": (re.compile(r"^(?:node|nodejs|bun|deno)$"), re.compile(r"^(?:-[A-Za-z]*[ep]|--eval|--print|eval)$")),
    "ruby": (re.compile(r"^ruby$"), re.compile(r"^-[A-Za-z]*e$")),
    "perl": (re.compile(r"^perl$"), re.compile(r"^-[A-Za-z0-9]*[eE]$")),
}

WRITE_APIS = {
    "python": re.compile(
        r"(?<!stdout)(?<!stderr)\.write(?:_text|_bytes)?\("
        r"|\bopen\((?:[^()\n]|\([^()\n]*\))*?,\s*['\"](?:[rwax]b?\+|[wax]b?|b[wax])['\"]"
        r"|\.open\(\s*['\"](?:[rwax]b?\+|[wax]b?|b[wax])['\"]"
        r"|\bmode\s*=\s*['\"][wax]"
        r"|\bshutil\.(?:copy\w*|move)\("
        r"|\bos\.(?:rename|replace)\("
    ),
    "node": re.compile(
        r"\b(?:writeFile|appendFile|copyFile|rename)(?:Sync)?\("
        r"|\bcreateWriteStream\("
        r"|\b(?:Bun|Deno)\.write(?:TextFile|File)?(?:Sync)?\("
    ),
    "ruby": re.compile(
        r"\b(?:File|IO)\.(?:write|binwrite|rename)\b"
        r"|\bFile\.open\b[^\n]*?,\s*['\"](?:[rwa]b?\+|[wa]b?)['\"]"
        r"|\bFileUtils\.(?:cp|mv|copy|move|install)\b"
    ),
    "perl": re.compile(
        r"\bopen\s*\(?\s*(?:my\s+)?[$\w]+\s*,\s*['\"]\s*(?:\+?>|\+<)"
    ),
}


def split_heredocs(cmd):
    """Return (shell_text, has_heredoc_redirect): heredoc bodies removed."""
    shell_lines = []
    pending = []  # delimiters whose bodies start on the next line
    redirect = False
    for line in cmd.split("\n"):
        if pending:
            if line.strip() == pending[0] or line.lstrip("\t") == pending[0]:
                pending.pop(0)
            continue
        delimiters = [m.group(2) for m in HEREDOC_START.finditer(line)]
        if delimiters and FILE_REDIRECT.search(QUOTED.sub("''", line)):
            redirect = True
        pending.extend(delimiters)
        shell_lines.append(line)
    return "\n".join(shell_lines), redirect


def inline_interpreters(shell):
    """Names of interpreters that run code given inline or on stdin."""
    found = set()
    for segment in SEGMENT_SPLIT.split(REDIRECTION.sub(" ", shell)):
        words = segment.split()
        for i, word in enumerate(words):
            word = word.rsplit("/", 1)[-1]
            for name, (binary, code_flag) in INTERPRETERS.items():
                if not binary.match(word):
                    continue
                args = words[i + 1 :]
                if any(code_flag.match(a) for a in args):
                    found.add(name)
                elif not [a for a in args if not a.startswith("-")]:
                    found.add(name)  # no script file: code arrives on stdin
    return found


def reasons_for(cmd):
    reasons = []
    shell, heredoc_redirect = split_heredocs(cmd)
    shell = QUOTED.sub("''", shell)
    if heredoc_redirect:
        reasons.append("a heredoc is redirected into a file")
    for name in sorted(inline_interpreters(shell)):
        if WRITE_APIS[name].search(cmd):
            reasons.append(f"inline {name} code writes to a file")
    if re.search(r"\btee\s+(?:-a\s+|--append\s+)?(?!/dev/)[^\s|;&>-]", shell):
        reasons.append("tee writes to a file")
    if re.search(r"\bsed\b[^|;&\n]*\s(?:-[nrEsuz]*i|--in-place)", shell):
        reasons.append("sed edits a file in place")
    if re.search(r"\bperl\b[^|;&\n]*\s-[lnpaw0-9]*i", shell):
        reasons.append("perl edits a file in place")
    return reasons


def main():
    try:
        cmd = json.load(sys.stdin).get("tool_input", {}).get("command") or ""
        reasons = reasons_for(cmd) if isinstance(cmd, str) else []
    except Exception:
        return 0
    if not reasons:
        return 0
    print(
        "Blocked: " + "; ".join(reasons) + ". "
        "Create and edit files with the Write and Edit tools instead of Bash. "
        "To apply the same change to many files, save the script to a file "
        "with Write and run that file.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
