"""DB の接続プールとトランザクション。

- 1つのリクエストを1つのトランザクションにする。`get_db` が渡す接続は、
  リクエストが正常に終われば commit、例外で終われば rollback される
- 複数のモジュールにまたがって書き込むときは、この接続を相手の `api.py` の関数に渡す
- プールは最初に DB を使うときに作る。DB を使わない API（/health など）は DB がなくても動く
"""

import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from pgvector.psycopg import register_vector_async
from psycopg import AsyncConnection, OperationalError
from psycopg.rows import TupleRow
from psycopg_pool import AsyncConnectionPool, PoolTimeout

from server.config import get_settings

type Connection = AsyncConnection[TupleRow]

_pool: AsyncConnectionPool[Connection] | None = None
_pool_lock = asyncio.Lock()


async def get_pool() -> AsyncConnectionPool[Connection]:
    global _pool
    async with _pool_lock:
        if _pool is None:
            pool = AsyncConnectionPool(
                get_settings().database_url.get_secret_value(),
                open=False,
                timeout=5,
                # Supabase の接続プーラー（トランザクションモード）でも動くように、
                # サーバー側のプリペアドステートメントを使わない
                kwargs={"connect_timeout": 5, "prepare_threshold": None},
                # pgvector の vector 型を list[float] とやり取りできるようにする
                configure=register_vector_async,
            )
            await pool.open(wait=False)
            _pool = pool
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def get_db() -> AsyncIterator[Connection]:
    """リクエストごとにプールから接続を借り、トランザクションの中で渡す。"""
    pool = await get_pool()
    try:
        async with pool.connection() as connection:
            yield connection
    except OperationalError, PoolTimeout:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from None


Db = Annotated[Connection, Depends(get_db)]
