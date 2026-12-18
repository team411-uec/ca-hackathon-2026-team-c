"""inventory モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class ProductInfo:
    """JAN コードで見つかった商品情報。取得できなかった項目は None。"""

    name: str
    manufacturer: str | None
    total_grams: Decimal | None
    package_count: int | None


class ProductLookup(Protocol):
    """JAN コードで商品情報を検索するポート。"""

    async def lookup(self, jan_code: str) -> ProductInfo | None:
        """JAN コードに一致する商品を検索する。

        Parameters
        ----------
        jan_code : str
            先頭のゼロを含む JAN コード。

        Returns
        -------
        ProductInfo | None
            一致した商品情報。一致する商品がなければ None。
        """
        ...


@dataclass(frozen=True)
class InventoryAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """

    product_lookup: ProductLookup | None = None
