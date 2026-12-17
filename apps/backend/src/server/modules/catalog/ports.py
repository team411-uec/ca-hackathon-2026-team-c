"""catalog モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from server.modules.catalog.domain.tea import Tea
from server.shared.db import Connection


class TeaRepository(Protocol):
    """JAN コードなどで茶葉を引いてほしい。"""

    async def find_by_jan(self, jan_code: str) -> Tea | None:
        """共有の茶葉（owner_user_id が NULL）だけを対象にする。一致が無ければ None。"""
        ...


class ImageStorageError(Exception):
    """写真の保存・署名付きURLの発行が技術的な理由で失敗したときに送出する。"""


class ImageStorage(Protocol):
    """写真を非公開のストレージに保存し、署名付きURLを発行してほしい。"""

    async def save(self, photo: bytes, *, content_type: str) -> str:
        """保存先のパスを返す。呼び出すたびに異なるパスになる。"""
        ...

    async def create_signed_url(self, path: str) -> str:
        """保存した写真の署名付きURLを返す。"""
        ...


@dataclass(frozen=True)
class CatalogAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    設定を読む（I/O が無い）アダプタも、/health が DB なしで動くのと同じ理由で、
    最初に使うときまで作らない「引数の無い関数」にする。
    """

    teas: Callable[[Connection], TeaRepository]
    image_storage: Callable[[], ImageStorage]
