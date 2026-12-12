from collections.abc import Iterator

import psycopg
from fastapi import HTTPException, status

from server.config import get_settings


def get_db() -> Iterator[psycopg.Connection]:
    """リクエストごとに接続し、終了時にコミットまたはロールバックして閉じる。"""
    settings = get_settings()
    try:
        with psycopg.connect(
            settings.database_url.get_secret_value(), connect_timeout=5
        ) as connection:
            yield connection
    except psycopg.OperationalError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from None
