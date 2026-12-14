"""フック共通の処理：ファイルが属する作業ツリーと、そこでの作業フェーズを調べる。

Claude Code の worktree（.claude/worktrees/<名前>/）の中で作業していても、
その worktree を基準にパスを判定する。
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
PHASES = ("test", "implement")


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
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    return Path(result.stdout.strip()) if result.returncode == 0 else PROJECT


def read_phase(root: Path) -> str:
    """作業フェーズ。worktree に .claude/phase がなければ、元のリポジトリのものを使う。"""
    for phase_file in (root / ".claude" / "phase", PROJECT / ".claude" / "phase"):
        if phase_file.exists():
            phase = phase_file.read_text(encoding="utf-8").strip()
            return phase if phase in PHASES else ""
    return ""
