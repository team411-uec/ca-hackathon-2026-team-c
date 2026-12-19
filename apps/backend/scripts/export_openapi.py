"""FastAPI の OpenAPI を JSON に書き出す。

アプリの API の型（apps/mobile/src/api/openapi.json）の元にする。

使い方（apps/backend で）::

    uv run python scripts/export_openapi.py            # apps/mobile/src/api/openapi.json に書く
    uv run python scripts/export_openapi.py <出力先>    # 別の場所に書く

DB には接続しない（アプリを組み立てて OpenAPI を作るだけ）。
"""

import json
import sys
from pathlib import Path

from server.main import create_app

DEFAULT_OUTPUT = Path(__file__).resolve().parents[2] / "mobile" / "src" / "api" / "openapi.json"


def main() -> None:
    """OpenAPI を書き出し、書いた場所とパスの数を表示する。"""
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    schema = create_app().openapi()
    output.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{output} に書き出しました（パス {len(schema['paths'])} 件）")


if __name__ == "__main__":
    main()
