"""バックエンドに変更があるとき、全チェックが通るまで Claude に作業を終わらせない（Stop フック）。

ruff・ty・pytest を流し、落ちたら decision: block で理由を返して作業を続けさせる。
直せずに同じ会話で3回続けて止めたら、無限に続かないよう終了を許す（CI で再び止まる）。
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
BACKEND = PROJECT / "apps" / "backend"
MAX_BLOCKS = 3
MAX_OUTPUT = 4000
NO_TESTS_COLLECTED = 5

CHECKS = (
    ("ruff check", ("ruff", "check", ".")),
    ("ruff format", ("ruff", "format", "--check", ".")),
    ("ty check", ("ty", "check")),
    ("pytest", ("pytest", "-q")),
)


def backend_changed() -> bool:
    result = subprocess.run(
        ["git", "status", "--porcelain", "--", "apps/backend"],
        cwd=PROJECT,
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(result.stdout.strip())


def run_checks() -> list[str]:
    failures = []
    for name, args in CHECKS:
        result = subprocess.run(
            ["uv", "run", "--quiet", *args],
            cwd=BACKEND,
            capture_output=True,
            text=True,
            check=False,
        )
        passed = result.returncode == 0 or (
            name == "pytest" and result.returncode == NO_TESTS_COLLECTED
        )
        if not passed:
            output = (result.stdout + result.stderr).strip()
            failures.append(f"## {name}\n{output[-1500:]}")
    return failures


def main() -> None:
    data = json.load(sys.stdin)
    if not backend_changed():
        return

    counter = Path(tempfile.gettempdir()) / f"claude-backend-gate-{data.get('session_id', 'x')}"
    failures = run_checks()
    if not failures:
        counter.unlink(missing_ok=True)
        return

    blocks = int(counter.read_text()) if counter.exists() else 0
    if blocks >= MAX_BLOCKS:
        counter.unlink(missing_ok=True)
        return
    counter.write_text(str(blocks + 1))

    reason = (
        "バックエンドのチェックが通っていないので、まだ作業を終えられません。"
        "テスト（apps/backend/tests/）を書き換えて通すのではなく、実装を直してください。\n\n"
        + "\n\n".join(failures)
    )[:MAX_OUTPUT]
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


if __name__ == "__main__":
    main()
