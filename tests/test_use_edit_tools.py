"""Black-box tests: feed the hook PreToolUse JSON and check its exit code.

Run with: python3 -m unittest discover -s tests
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "use-edit-tools.py"


def run_hook(stdin):
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=10,
    )


def run_command(command):
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    return run_hook(json.dumps(payload))


BLOCKED = {
    # heredoc redirected into a file
    "heredoc_redirect_after": "cat <<'EOF' > notes.md\nhello\nEOF",
    "heredoc_redirect_before": "cat > notes.md <<EOF\nhello\nEOF",
    "heredoc_append": "cat >> notes.md <<-EOF\n\thello\n\tEOF",
    "heredoc_on_second_line": "mkdir -p docs\ncat > docs/a.md <<'EOF'\nhi\nEOF",
    "heredoc_after_and": "mkdir -p docs && cat <<EOF > docs/a.md\nhi\nEOF",
    # inline Python
    "python_c_open_w": "python3 -c \"open('a.txt', 'w').write('x')\"",
    "python_c_write_text": "python3 -c \"from pathlib import Path; Path('a').write_text('x')\"",
    "python_c_open_append": "python -c \"f = open('log', 'a'); f.write('x')\"",
    "python_c_open_mode_kw": "python3 -c \"open('a', mode='w')\"",
    "python_c_nested_call": "python3 -c \"open(os.path.join('a', 'b'), 'w')\"",
    "python_c_r_plus": "python3 -c \"f = open('a', 'r+')\"",
    "python_c_shutil": "python3 -c \"import shutil; shutil.copy('a', 'b')\"",
    "python_heredoc_stdin": (
        "python3 - <<'EOF'\n"
        "from pathlib import Path\n"
        "p = Path('src/app.py')\n"
        "p.write_text(p.read_text().replace('a', 'b'))\n"
        "EOF"
    ),
    "python_bare_heredoc": "python3 <<EOF\nopen('a', 'w').write('x')\nEOF",
    "python_heredoc_spaced_quoted": "python3 << 'EOF'\nopen('a', 'w')\nEOF",
    "python_dash_heredoc_spaced": "python3 - << EOF\nopen('a', 'w')\nEOF",
    "python_heredoc_2to1": "python3 - <<'EOF' 2>&1\nopen('a', 'w')\nEOF",
    "python_heredoc_dev_null": "python3 - <<'EOF' 2>/dev/null\nopen('a', 'w')\nEOF",
    "python_heredoc_stdout_null": "python3 - <<'EOF' > /dev/null\nopen('a', 'w')\nEOF",
    "python_here_string": "python3 <<< \"open('a', 'w').write('x')\"",
    "python_path_open_w": "python3 -c \"from pathlib import Path; f = Path('a').open('w')\"",
    "node_heredoc_spaced": "node << 'EOF'\nrequire('fs').writeFileSync('a', 'x')\nEOF",
    "ruby_heredoc_2to1": "ruby - <<'EOF' 2>&1\nFile.write('a', 'x')\nEOF",
    "perl_heredoc_spaced": "perl << 'EOF'\nopen(my $fh, '>', 'a');\nEOF",
    "python_piped_stdin": "printf \"open('a','w').write('x')\" | python3",
    "python_full_path": "/usr/bin/python3 -c \"open('a', 'w')\"",
    "uv_run_python": "uv run python -c \"open('a', 'w').write('x')\"",
    # inline Node / Bun / Deno
    "node_e_write_file_sync": "node -e \"require('fs').writeFileSync('a', 'x')\"",
    "node_eval_append": "node --eval \"fs.appendFileSync('a', 'x')\"",
    "node_heredoc": "node <<'EOF'\nconst fs = require('fs');\nfs.writeFileSync('a', 'x');\nEOF",
    "bun_write": "bun -e \"await Bun.write('a', 'x')\"",
    # inline Ruby
    "ruby_file_write": "ruby -e \"File.write('a', 'x')\"",
    "ruby_file_open_w": "ruby -e 'File.open(\"a\", \"w\") { |f| f.puts 1 }'",
    # inline Perl
    "perl_open_write": "perl -e 'open(my $fh, \">\", \"a\"); print $fh 1'",
    "perl_open_two_arg": "perl -e 'open(FH, \">a.txt\"); print FH 1'",
    # tee
    "tee_file": "echo hi | tee notes.md",
    "tee_append": "echo hi | tee -a notes.md",
    # in-place edits
    "sed_i": "sed -i 's/a/b/' file.txt",
    "sed_i_bsd": "sed -i '' 's/a/b/' file.txt",
    "sed_i_backup": "sed -i.bak 's/a/b/' file.txt",
    "sed_Ei": "sed -Ei 's/a+/b/' file.txt",
    "sed_in_place_long": "sed --in-place 's/a/b/' file.txt",
    "perl_pi": "perl -pi -e 's/a/b/' file.txt",
    "perl_i_pe": "perl -i -pe 's/a/b/' file.txt",
}

ALLOWED = {
    # agreed out of scope: plain redirects and script files
    "echo_redirect": "echo x > out.txt",
    "command_to_log": "npm test > out.log 2>&1",
    "python_script_file": "python3 scripts/migrate.py",
    "python_module": "python3 -m pytest tests",
    "python_script_quoted_path": "python3 'my script.py'",
    "python_script_redirected": "python3 script.py > out.log 2>&1",
    "python_script_stdin_file": "python3 script.py < in.txt",
    "python_script_with_open_w_in_commit": "python3 run.py 2>&1 && git commit -m \"open(p, 'w')\"",
    "node_script_file": "node scripts/build.js",
    # reads and stdout writes
    "python_c_read": "python3 -c \"print(open('a').read())\"",
    "python_c_open_rb": "python3 -c \"open('a', 'rb').read()\"",
    "python_c_file_named_w": "python3 -c \"print(open('w').read())\"",
    "ruby_open_read": "ruby -e 'File.open(\"a\") { |f| puts f.read }'",
    "python_c_stdout_write": "python3 -c \"import sys; sys.stdout.write('x')\"",
    "python_c_stderr_write": "python3 -c \"import sys; sys.stderr.write('x')\"",
    "python_json_from_stdin": "cat data.json | python3 -c \"import json,sys; print(json.load(sys.stdin))\"",
    "node_read": "node -e \"console.log(require('fs').readFileSync('a', 'utf8'))\"",
    "node_stdout_write": "node -e \"process.stdout.write('x')\"",
    "ruby_read": "ruby -e 'puts File.read(\"a\")'",
    "perl_print": "perl -ne 'print if /a/' file.txt",
    "perl_read_open": "perl -e 'open(my $fh, \"<\", \"a\"); print <$fh>'",
    "perl_comparison": "perl -e 'print 1 if 2 > 1'",
    "perl_module_flag": "perl -Mstrict -ne 'print' file.txt",
    # sed and grep without in-place editing
    "sed_n": "sed -n '1,20p' file.txt",
    "sed_pipe_grep_i": "sed 's/a/b/' file.txt | grep -i foo",
    "grep_i": "grep -i pattern file.txt",
    # heredocs that do not write a file
    "heredoc_to_stdin": "cat <<'EOF' | kubectl apply -f -\nkind: Pod\nEOF",
    "heredoc_commit_message": (
        "git commit -m \"$(cat <<'EOF'\n"
        "Fix the parser\n"
        "\n"
        "Avoid open(p, 'w') > out when sed -i runs.\n"
        "EOF\n"
        ")\""
    ),
    "heredoc_body_mentions_tee": "gh pr create --body-file - <<'EOF'\nUse tee notes.md and sed -i here.\nEOF",
    "heredoc_to_stderr": "cat <<EOF >&2\nwarning\nEOF",
    # redirects that do not touch a file
    "dev_null": "ls missing 2>/dev/null",
    "dev_null_spaced": "ls missing > /dev/null",
    "tee_dev_stderr": "echo hi | tee /dev/stderr",
    "tee_no_file": "echo hi | tee",
    # patterns that only appear inside quoted text
    "commit_message_mentions_python": "git commit -m \"python3 -c open('a', 'w')\"",
    "script_then_commit": "python3 run.py && git commit -m \"fix open(p, 'w')\"",
    "echo_mentions_sed_i": "echo \"run sed -i to edit\"",
    # an empty command
    "empty": "",
}


class BlockedCommands(unittest.TestCase):
    def test_blocked(self):
        for name, command in BLOCKED.items():
            with self.subTest(name=name):
                result = run_command(command)
                self.assertEqual(result.returncode, 2, command)
                self.assertIn("Write and Edit tools", result.stderr)


class AllowedCommands(unittest.TestCase):
    def test_allowed(self):
        for name, command in ALLOWED.items():
            with self.subTest(name=name):
                result = run_command(command)
                self.assertEqual(result.returncode, 0, f"{command}\n{result.stderr}")
                self.assertEqual(result.stderr, "")


class BrokenInput(unittest.TestCase):
    """Anything the hook cannot read must let the command through."""

    def test_fails_open(self):
        cases = {
            "empty_stdin": "",
            "not_json": "not json",
            "json_list": "[1, 2]",
            "no_tool_input": "{}",
            "command_not_string": json.dumps({"tool_input": {"command": 42}}),
            "command_null": json.dumps({"tool_input": {"command": None}}),
        }
        for name, stdin in cases.items():
            with self.subTest(name=name):
                result = run_hook(stdin)
                self.assertEqual(result.returncode, 0)


class Message(unittest.TestCase):
    def test_names_every_reason(self):
        result = run_command("sed -i 's/a/b/' f && echo x | tee g")
        self.assertEqual(result.returncode, 2)
        self.assertIn("sed edits a file in place", result.stderr)
        self.assertIn("tee writes to a file", result.stderr)


if __name__ == "__main__":
    unittest.main()
