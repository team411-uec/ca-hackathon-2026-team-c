"""AI が編集したバックエンドの Python ファイルに、ruff と ty をかける（PostToolUse フック）。

Claude Code（Edit・Write）と Codex（apply_patch）の両方から呼ぶ。

問題があれば終了コード 2 で結果を Claude に返し、その場で直させる。
テストを書くフェーズ（test）では、まだない関数・モジュールの import は見逃す。
テストを先に書くと、実装がまだないので import できないのが当然だからだ。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from hook_common import PROJECT, edited_paths, find_root, read_phase

MAX_OUTPUT = 4000
# テストを書くフェーズで見逃す ty のルール（まだない import）
RED_PHASE_IGNORES = ("import-not-found", "missing-module-member")


def run(backend: Path, *args: str) -> tuple[bool, str]:
    result = subprocess.run(
        ["uv", "run", "--quiet", *args],
        cwd=backend,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def check(root: Path, targets: list[str]) -> list[str]:
    """root の apps/backend の中の targets（apps/backend からの相対パス）を確かめる。"""
    backend = root / "apps" / "backend"
    ty_args = ["ty", "check", *targets]
    if read_phase(root) == "test":
        for rule in RED_PHASE_IGNORES:
            ty_args += ["--ignore", rule]

    problems = []
    for name, args in (
        ("ruff check", ("ruff", "check", *targets)),
        ("ruff format（uv run ruff format で直せる）", ("ruff", "format", "--check", *targets)),
        ("ty check", tuple(ty_args)),
    ):
        ok, output = run(backend, *args)
        if not ok:
            problems.append(f"## {name}\n{output}")
    return problems


def main() -> None:
    data = json.load(sys.stdin)
    cwd = Path(str(data.get("cwd") or PROJECT))
    # 作業ツリーごとに、apps/backend の中の .py をまとめる
    by_root: dict[Path, list[str]] = {}
    for path in edited_paths(data, cwd):
        if path.suffix != ".py" or not path.exists():
            continue
        root = find_root(path)
        try:
            target = path.relative_to(root / "apps" / "backend").as_posix()
        except ValueError:
            continue
        by_root.setdefault(root, []).append(target)

    problems = []
    for root, targets in by_root.items():
        problems += check(root, targets)

    if problems:
        names = "、".join(t for targets in by_root.values() for t in targets)
        report = "\n\n".join(problems)[:MAX_OUTPUT]
        message = f"{names} に問題があります。直してから次に進んでください。\n\n{report}"
        print(message, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
