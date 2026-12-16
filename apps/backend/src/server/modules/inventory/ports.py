"""inventory モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from dataclasses import dataclass
from typing import Protocol

from server.modules.inventory.domain.product import Product


class ProductLookupError(Exception):
    """Yahoo!ショッピングへの問い合わせが技術的な理由（通信障害・5xxなど）で失敗したときに送出する。"""


class ProductLookup(Protocol):
    """JANコードで商品を引いてほしい。"""

    async def find_by_jan(self, jan_code: str) -> Product | None:
        """ヒットが無ければ None を返す。通信障害は ProductLookupError を送出する。"""
        ...


@dataclass(frozen=True)
class InventoryAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """
