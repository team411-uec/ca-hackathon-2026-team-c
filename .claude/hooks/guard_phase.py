"""作業フェーズに応じて、AI が編集してよいファイルを制限する（PreToolUse フック）。

Claude Code（.claude/settings.json）と Codex（.codex/hooks.json）の両方から呼ぶ。

フェーズはリポジトリ直下の .claude/phase に人が書く（git では管理しない）。
  test      : テストを書くフェーズ。実装（apps/backend/src/）を編集させない
  implement : 実装するフェーズ。テスト（apps/backend/tests/）と仕様（docs/）を編集させない
  （なし）  : 制限なし
品質管理の設定（.claude/hooks/、.claude/settings.json、.claude/settings.local.json、.claude/phase、
.codex/）と、フックを止められるホームの設定（~/.claude/settings.json、~/.codex/ など）は、
フェーズに関係なく編集させない。settings.local.json などは、人がフックを止めるための抜け道なので守る。

Edit・Write などはファイルのパスで、Codex の apply_patch はパッチに書かれたファイルで判定する。
Bash はコマンドを字句に分けて、書き込み先だけを判定する。
（書き込み先：リダイレクト先、rm・mv・sed -i などの対象）
読むだけのコマンドは止めない。
"""

from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path

from hook_common import PROJECT, edited_paths, find_root, patch_paths, read_phase, resolve

PROTECTED = (
    ".claude/hooks/",
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".claude/phase",
    ".codex/",
)
# フックを止められる、ホームにある設定
HOME_PROTECTED = (
    Path.home() / ".claude" / "settings.json",
    Path.home() / ".claude" / "settings.local.json",
    Path.home() / ".codex" / "config.toml",
    Path.home() / ".codex" / "hooks.json",
    Path.home() / ".codex" / "requirements.toml",
)
PROTECTED_MESSAGE = (
    "品質管理の設定（.claude/hooks/、.claude/settings*.json、.claude/phase、.codex/、"
    "ホームの Claude Code・Codex の設定）は AI からは変更できません。"
    "変更が必要なら、理由を書いて人に頼んでください。"
)
# シェルとして扱うツール名（Claude Code と Codex は Bash。念のため Codex の別名も含める）
SHELL_TOOLS = {"Bash", "shell", "local_shell", "exec_command"}
PHASE_RULES = {
    "test": (
        ("apps/backend/src/",),
        "いまはテストを書くフェーズなので、実装（apps/backend/src/）は編集できません。"
        "テストを書いて、新しいテストが失敗する（Red）ことを確かめたら作業を終えてください。",
    ),
    "implement": (
        ("apps/backend/tests/", "docs/"),
        "いまは実装フェーズなので、テスト（apps/backend/tests/）と仕様（docs/）は編集できません。"
        "テストや仕様が間違っていると思ったら、編集せずに理由を報告してください。",
    ),
}

# 引数のファイルをすべて書き換える（消す）コマンド
WRITES_ALL_ARGS = {
    "rm", "rmdir", "unlink", "shred", "tee", "truncate", "touch",
    "chmod", "chown", "mkdir", "mv",
}
# 最後の引数（コピー先）だけを書き換えるコマンド
WRITES_LAST_ARG = {"cp", "install", "ln", "rsync"}
# git のうち、引数のパスを書き換えるサブコマンド
GIT_WRITES = {"checkout", "restore", "rm", "mv", "clean"}
# コマンド名の前に付く、コマンドではない語
PREFIXES = {"sudo", "command", "exec", "env", "time", "nohup", "builtin"}
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC = re.compile(r"(?<!<)<<-?(?!<)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
PUNCT = set("();<>|&")


def block(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(2)


def is_under(relative: str, prefixes: tuple[str, ...]) -> bool:
    return any(relative == p.rstrip("/") or relative.startswith(p) for p in prefixes)


def violation(path: Path) -> str | None:
    if path in HOME_PROTECTED:
        return PROTECTED_MESSAGE
    root = find_root(path)
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        return None
    if is_under(relative, PROTECTED):
        return PROTECTED_MESSAGE
    rule = PHASE_RULES.get(read_phase(root))
    if rule and is_under(relative, rule[0]):
        return rule[1]
    return None


def strip_heredocs(command: str) -> str:
    """ヒアドキュメントの本文を取り除く（本文の中の > などを書き込みと誤認しないため）。"""
    kept: list[str] = []
    terminators: list[str] = []
    for line in command.split("\n"):
        if terminators:
            if line.strip() == terminators[0]:
                terminators.pop(0)
            continue
        kept.append(line)
        terminators.extend(m.group(2) for m in HEREDOC.finditer(line))
    return "\n".join(kept)


def tokenize(text: str) -> list[str]:
    try:
        lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)
    except ValueError:
        # 引用符が閉じていないなどで分けられないときは、引用符を無視して粗く分ける
        return [t.strip("'\"") for t in re.findall(r"[^\s;&|<>()]+|[;&|<>()]+", text)]


def is_punct(token: str) -> bool:
    return bool(token) and all(c in PUNCT for c in token)


def command_targets(words: list[str], here: Path) -> tuple[list[Path], Path]:
    """1つのコマンドが書き換えるファイルと、実行後のカレントディレクトリ。"""
    while words and (ENV_ASSIGN.match(words[0]) or words[0] in PREFIXES):
        words = words[1:]
    if not words:
        return [], here
    name = Path(words[0]).name
    args = words[1:]
    paths = [a for a in args if not a.startswith("-")]

    if name == "cd":
        return [], resolve(paths[0], here) if paths else here
    if name in WRITES_ALL_ARGS:
        targets = paths
    elif name in WRITES_LAST_ARG:
        targets = paths[-1:]
    elif name in ("sed", "perl") and any(
        a.startswith("--in-place") or (a.startswith("-") and not a.startswith("--") and "i" in a)
        for a in args
    ):
        targets = paths
    elif name == "git" and args and args[0] in GIT_WRITES:
        targets = [a for a in args[1:] if not a.startswith("-")]
    else:
        targets = []
    return [resolve(t, here) for t in targets], here


def bash_targets(command: str, cwd: Path) -> list[Path]:
    tokens = tokenize(strip_heredocs(command).replace("\n", " ; "))
    targets: list[Path] = []
    here = cwd
    words: list[str] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if not is_punct(token):
            words.append(token)
            i += 1
            continue
        following = tokens[i + 1] if i + 1 < len(tokens) else ""
        if ">" in token and not token.startswith("<"):
            # 出力のリダイレクト。2>&1 のような fd の複製と、/dev/null は書き込み先にしない
            if following and not is_punct(following):
                if not (token.endswith("&") and (following.isdigit() or following == "-")):
                    targets.append(resolve(following, here))
                i += 2
            else:
                i += 1
            continue
        if token.startswith("<"):
            i += 2 if following and not is_punct(following) else 1
            continue
        found, here = command_targets(words, here)
        targets.extend(found)
        words = []
        i += 1
    found, _ = command_targets(words, here)
    targets.extend(found)
    return targets


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        block("フックの入力を読めなかったので、安全のため操作を止めました。")
    tool_input = data.get("tool_input") or {}
    cwd = Path(data.get("cwd") or str(PROJECT))

    if data.get("tool_name") in SHELL_TOOLS:
        command = tool_input.get("command") or ""
        if isinstance(command, list):
            command = shlex.join(str(c) for c in command)
        # シェルから apply_patch を呼ぶ形（ヒアドキュメントでパッチを渡す）も見る
        targets = bash_targets(command, cwd) + [resolve(p, cwd) for p in patch_paths(command)]
        for target in targets:
            message = violation(target)
            if message:
                block(f"{message}\n（シェルで {target} を書き換えようとしています）")
        return

    for target in edited_paths(data, cwd):
        message = violation(target)
        if message:
            block(f"{message}\n（{target} を書き換えようとしています）")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # noqa: BLE001  想定外の失敗で黙って通さない
        block(f"編集を制限するフックが失敗したので、安全のため操作を止めました: {error!r}")
