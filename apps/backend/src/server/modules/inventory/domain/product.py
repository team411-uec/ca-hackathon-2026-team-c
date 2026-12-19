"""Yahoo!ショッピング商品検索で見つかった商品情報。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    name: str
    maker: str | None
    price: int | None
    image_url: str | None
