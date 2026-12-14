"""作業フェーズに応じて、Claude が編集してよいファイルを制限する（PreToolUse フック）。

フェーズはリポジトリ直下の .claude/phase に人が書く（git では管理しない）。
  test      : テストを書くフェーズ。実装（apps/backend/src/）を編集させない
  implement : 実装するフェーズ。テスト（apps/backend/tests/）と仕様（docs/）を編集させない
  （なし）  : 制限なし
品質管理の設定（.claude/hooks/、.claude/settings.json、.claude/phase）は、フェーズに関係なく編集させない。
"""

import json
import os
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
PHASE_FILE = PROJECT / ".claude" / "phase"

PROTECTED = (".claude/hooks/", ".claude/settings.json", ".claude/phase")
# シェルでファイルを書き換えうる操作。読むだけのコマンド（cat など）は止めない
SHELL_WRITES = (">", "tee ", "rm ", "mv ", "cp ", "sed -i", "truncate ", "chmod ", "ln ", "git checkout", "git restore")
PROTECTED_MESSAGE = (
    "品質管理の設定（.claude/hooks/、.claude/settings.json、.claude/phase）は Claude からは変更できません。"
    "変更が必要なら、理由を書いて人に頼んでください。"
)

PHASE_RULES = {
    "test": (
        ("apps/backend/src/",),
        "いまはテストを書くフェーズなので、実装（apps/backend/src/）は編集できません。"
        "テストを書いて、失敗することを確かめたら作業を終えてください。",
    ),
    "implement": (
        ("apps/backend/tests/", "docs/"),
        "いまは実装フェーズなので、テスト（apps/backend/tests/）と仕様（docs/）は編集できません。"
        "テストや仕様が間違っていると思ったら、編集せずに理由を報告してください。",
    ),
}


def block(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(2)


def to_project_path(raw: str, cwd: str) -> str | None:
    path = Path(raw)
    if not path.is_absolute():
        path = Path(cwd) / path
    try:
        return path.resolve().relative_to(PROJECT).as_posix()
    except ValueError:
        return None


def is_under(relative: str, prefixes: tuple[str, ...]) -> bool:
    return any(relative == p.rstrip("/") or relative.startswith(p) for p in prefixes)


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        block("フックの入力を読めなかったので、安全のため操作を止めました。")
    tool_input = data.get("tool_input") or {}

    if data.get("tool_name") == "Bash":
        command = tool_input.get("command") or ""
        touches_protected = any(p.rstrip("/") in command for p in PROTECTED)
        if touches_protected and any(w in command for w in SHELL_WRITES):
            block(PROTECTED_MESSAGE)
        return

    raw = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    if not raw:
        return
    relative = to_project_path(raw, data.get("cwd") or str(PROJECT))
    if relative is None:
        return
    if is_under(relative, PROTECTED):
        block(PROTECTED_MESSAGE)

    phase = PHASE_FILE.read_text(encoding="utf-8").strip() if PHASE_FILE.exists() else ""
    if phase in PHASE_RULES:
        prefixes, message = PHASE_RULES[phase]
        if is_under(relative, prefixes):
            block(message)


if __name__ == "__main__":
    main()
