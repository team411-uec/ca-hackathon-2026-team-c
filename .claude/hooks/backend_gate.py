"""バックエンドのチェックが通るまで、Claude に作業を終わらせない（Stop フック）。

ブランチの分岐元（origin/main）からバックエンドに変更があれば、ruff・ty・lint-imports・pytest を流す。
途中でコミットしていても、分岐元との差分で判定する。
  test フェーズ  : lint と型が通り、テストが「失敗する」（Red）ことを求める
  それ以外       : lint・型・テストがすべて通ることを求める（テスト 0 件は失敗。CI と同じ）
落ちたら decision: block で理由を返して作業を続けさせる。
直せずに同じ会話で3回続けて止めたら、無限に続かないよう終了を許す（CI で再び止まる）。
前回通ったときから何も変わっていなければ、チェックを流し直さない。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from hook_common import PROJECT, git_root, read_phase

MAX_BLOCKS = 3
MAX_OUTPUT = 4000
BACKEND = "apps/backend"
RED_PHASE_IGNORES = ("import-not-found", "missing-module-member")
PYTEST_PASSED = 0
PYTEST_FAILED = 1
PYTEST_COLLECTION_ERROR = 2
PYTEST_NO_TESTS = 5


def git(root: Path, *args: str) -> tuple[int, str]:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=False
    )
    return result.returncode, result.stdout


def merge_base(root: Path) -> str:
    for base in ("origin/main", "main"):
        code, out = git(root, "merge-base", "HEAD", base)
        if code == 0 and out.strip():
            return out.strip()
    return "HEAD"


def backend_changed(root: Path) -> bool:
    code, _ = git(root, "diff", "--quiet", merge_base(root), "--", BACKEND)
    _, untracked = git(root, "ls-files", "--others", "--exclude-standard", "--", BACKEND)
    return code != 0 or bool(untracked.strip())


def fingerprint(root: Path, phase: str) -> str:
    """いまのバックエンドの状態を表す値。前回通ったときと同じならチェックを省く。"""
    digest = hashlib.sha256(phase.encode())
    for args in (
        ("rev-parse", "HEAD"),
        ("diff", "HEAD", "--", BACKEND),
        ("ls-files", "--others", "--exclude-standard", "--", BACKEND),
    ):
        digest.update(git(root, *args)[1].encode())
    _, untracked = git(root, "ls-files", "--others", "--exclude-standard", "--", BACKEND)
    for name in untracked.split():
        file = root / name
        if file.is_file():
            digest.update(file.read_bytes())
    return digest.hexdigest()


def run(backend: Path, *args: str) -> tuple[int, str]:
    result = subprocess.run(
        ["uv", "run", "--quiet", *args],
        cwd=backend,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode, (result.stdout + result.stderr).strip()


def run_checks(backend: Path, phase: str) -> list[str]:
    ty_args = ["ty", "check"]
    if phase == "test":
        for rule in RED_PHASE_IGNORES:
            ty_args += ["--ignore", rule]

    failures = []
    for name, args in (
        ("ruff check", ("ruff", "check", ".")),
        ("ruff format", ("ruff", "format", "--check", ".")),
        ("ty check", tuple(ty_args)),
        ("lint-imports（依存のルール。docs/backend.md）", ("lint-imports",)),
    ):
        code, output = run(backend, *args)
        if code != 0:
            failures.append(f"## {name}\n{output[-1500:]}")

    code, output = run(backend, "pytest", "-q")
    if phase == "test":
        if code == PYTEST_PASSED:
            failures.append(
                "## pytest\nテストがすべて通っています。"
                "新しい振る舞いを確かめるテストが、実装がない今は失敗する（Red）ようにしてください。"
            )
        elif code == PYTEST_NO_TESTS:
            failures.append("## pytest\nテストが 1 件もありません。")
        elif code not in (PYTEST_FAILED, PYTEST_COLLECTION_ERROR):
            failures.append(f"## pytest（終了コード {code}）\n{output[-1500:]}")
    elif code != PYTEST_PASSED:
        failures.append(f"## pytest（終了コード {code}）\n{output[-1500:]}")
    return failures


def load_state(path: Path) -> dict[str, object]:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def main() -> None:
    data = json.load(sys.stdin)
    root = git_root(Path(data.get("cwd") or str(PROJECT)))
    if not backend_changed(root):
        return

    phase = read_phase(root)
    session = data.get("session_id", "x")
    state_file = Path(tempfile.gettempdir()) / f"claude-backend-gate-{session}.json"
    state = load_state(state_file)
    current = fingerprint(root, phase)
    if state.get("passed") == current:
        return

    failures = run_checks(root / BACKEND, phase)
    if not failures:
        state_file.write_text(json.dumps({"passed": current, "blocks": 0}))
        return

    blocks = int(state.get("blocks") or 0)
    if blocks >= MAX_BLOCKS:
        state_file.write_text(json.dumps({"blocks": 0}))
        return
    state_file.write_text(json.dumps({"blocks": blocks + 1}))

    if phase == "test":
        head = (
            "テストを書くフェーズの条件を満たしていないので、まだ作業を終えられません。"
            "lint と型を直し、新しいテストが失敗する状態で終えてください。"
        )
    else:
        head = (
            "バックエンドのチェックが通っていないので、まだ作業を終えられません。"
            "テスト（apps/backend/tests/）を書き換えて通すのではなく、実装を直してください。"
        )
    reason = (head + "\n\n" + "\n\n".join(failures))[:MAX_OUTPUT]
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


if __name__ == "__main__":
    main()
