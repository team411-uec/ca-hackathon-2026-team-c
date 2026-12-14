"""フック共通の処理：ファイルが属する作業ツリーと、そこでの作業フェーズを調べる。

Claude Code と Codex の両方から呼ばれる。
- Claude Code は CLAUDE_PROJECT_DIR でリポジトリの場所を渡す
- Codex には同じ変数がないので、作業ディレクトリから git のルートを探す
worktree（.claude/worktrees/<名前>/ など）の中で作業していても、その worktree を基準にパスを判定する。
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

PHASES = ("test", "implement")
# Codex の apply_patch のパッチに出てくる、書き換えるファイルの行
PATCH_FILE = re.compile(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", re.MULTILINE)


def git(cwd: Path, *args: str) -> str | None:
    result = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
    )
    output = result.stdout.strip()
    return output if result.returncode == 0 and output else None


def detect_project() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    top = git(Path.cwd(), "rev-parse", "--show-toplevel")
    return Path(top).resolve() if top else Path.cwd()


PROJECT = detect_project()


def resolve(raw: str, cwd: Path) -> Path:
    """コマンドやツールに渡されたパスを、絶対パスにする（存在しなくてよい）。"""
    expanded = os.path.expanduser(os.path.expandvars(raw))
    return Path(os.path.normpath(cwd / expanded))


def find_root(path: Path) -> Path:
    """path を含む git の作業ツリー（worktree を含む）の一番上。見つからなければ PROJECT。"""
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return candidate
    return PROJECT


def git_root(cwd: Path) -> Path:
    top = git(cwd, "rev-parse", "--show-toplevel")
    return Path(top) if top else PROJECT


def main_root(root: Path) -> Path:
    """worktree の元になったリポジトリの一番上。worktree でなければ root と同じ。"""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).parent if common else PROJECT


def read_phase(root: Path) -> str:
    """作業フェーズ。worktree に .claude/phase がなければ、元のリポジトリのものを使う。"""
    for base in (root, main_root(root), PROJECT):
        phase_file = base / ".claude" / "phase"
        if phase_file.exists():
            phase = phase_file.read_text(encoding="utf-8").strip()
            return phase if phase in PHASES else ""
    return ""


def patch_paths(text: str) -> list[str]:
    """apply_patch のパッチ本文から、書き換えるファイルのパスを取り出す。"""
    return PATCH_FILE.findall(text)


def edited_paths(data: dict[str, object], cwd: Path) -> list[Path]:
    """Edit・Write（Claude Code）と apply_patch（Codex）で書き換えるファイル。"""
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if isinstance(raw, str) and raw:
        return [resolve(raw, cwd)]
    command = tool_input.get("command")
    if data.get("tool_name") == "apply_patch" and isinstance(command, str):
        return [resolve(p, cwd) for p in patch_paths(command)]
    return []
