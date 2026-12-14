"""Claude が編集したバックエンドの Python ファイルに、ruff と ty をかける（PostToolUse フック）。

問題があれば終了コード 2 で結果を Claude に返し、その場で直させる。
"""

import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
BACKEND = PROJECT / "apps" / "backend"
MAX_OUTPUT = 4000


def run(*args: str) -> tuple[bool, str]:
    result = subprocess.run(
        ["uv", "run", "--quiet", *args],
        cwd=BACKEND,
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
    path = Path(raw)
    if not path.is_absolute():
        path = Path(data.get("cwd") or str(PROJECT)) / path
    try:
        target = path.resolve().relative_to(BACKEND).as_posix()
    except ValueError:
        return

    problems = []
    for name, args in (
        ("ruff check", ("ruff", "check", target)),
        ("ruff format（uv run ruff format で直せる）", ("ruff", "format", "--check", target)),
        ("ty check", ("ty", "check", target)),
    ):
        ok, output = run(*args)
        if not ok:
            problems.append(f"## {name}\n{output}")

    if problems:
        report = "\n\n".join(problems)[:MAX_OUTPUT]
        print(f"{target} に問題があります。直してから次に進んでください。\n\n{report}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
