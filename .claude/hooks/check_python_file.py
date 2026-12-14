"""Claude が編集したバックエンドの Python ファイルに、ruff と ty をかける（PostToolUse フック）。

問題があれば終了コード 2 で結果を Claude に返し、その場で直させる。
テストを書くフェーズ（test）では、まだない関数・モジュールの import は見逃す。
テストを先に書くと、実装がまだないので import できないのが当然だからだ。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from hook_common import PROJECT, find_root, read_phase, resolve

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


def main() -> None:
    data = json.load(sys.stdin)
    raw = (data.get("tool_input") or {}).get("file_path") or ""
    if not raw.endswith(".py"):
        return
    path = resolve(raw, Path(data.get("cwd") or str(PROJECT)))
    root = find_root(path)
    backend = root / "apps" / "backend"
    try:
        target = path.relative_to(backend).as_posix()
    except ValueError:
        return

    ty_args = ["ty", "check", target]
    if read_phase(root) == "test":
        for rule in RED_PHASE_IGNORES:
            ty_args += ["--ignore", rule]

    problems = []
    for name, args in (
        ("ruff check", ("ruff", "check", target)),
        ("ruff format（uv run ruff format で直せる）", ("ruff", "format", "--check", target)),
        ("ty check", tuple(ty_args)),
    ):
        ok, output = run(backend, *args)
        if not ok:
            problems.append(f"## {name}\n{output}")

    if problems:
        report = "\n\n".join(problems)[:MAX_OUTPUT]
        message = f"{target} に問題があります。直してから次に進んでください。\n\n{report}"
        print(message, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
