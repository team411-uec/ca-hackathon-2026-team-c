"""Yahoo!ショッピングの商品検索 API を使う出口アダプタ。"""

import re

import httpx
from pydantic import BaseModel

from server.modules.inventory.domain.package_contents import extract_package_contents
from server.modules.inventory.ports import ProductInfo

_SEARCH_URL = "https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch"
_JAN_CODE = re.compile(r"(?:[0-9]{8}|[0-9]{13})")
_MANUFACTURER = re.compile(r"(?:^|[\r\n])(?:メーカー|製造元)[ \t]*[：:][ \t]*([^\r\n]+)")


class _YahooHit(BaseModel):
    name: str
    description: str | None = None


class _YahooSearchResult(BaseModel):
    hits: list[_YahooHit]


class YahooProductLookup:
    """JAN コードで Yahoo!ショッピングの商品を検索する。"""

    def __init__(self, client: httpx.AsyncClient, client_id: str) -> None:
        self._client = client
        self._client_id = client_id

    async def lookup(self, jan_code: str) -> ProductInfo | None:
        """JAN に対応する商品情報を取得する。

        Parameters
        ----------
        jan_code : str
            チェックデジットを含む8桁または13桁の半角数字。

        Returns
        -------
        ProductInfo | None
            最初に見つかった商品。一致する商品がなければ None。

        Raises
        ------
        ValueError
            JAN コードまたはレスポンスが不正な場合。
        httpx.HTTPError
            HTTP ステータスや通信のエラーが起きた場合。
        """
        if _JAN_CODE.fullmatch(jan_code) is None:
            raise ValueError("JAN code must contain exactly 8 or 13 ASCII digits")
        checksum = sum(
            int(digit) * (1 if index % 2 == 0 else 3)
            for index, digit in enumerate(reversed(jan_code))
        )
        if checksum % 10:
            raise ValueError("JAN code has an invalid check digit")

        response = await self._client.get(
            _SEARCH_URL, params={"appid": self._client_id, "jan_code": jan_code}
        )
        response.raise_for_status()
        result = _YahooSearchResult.model_validate_json(response.content)
        if not result.hits:
            return None

        hit = result.hits[0]
        description = hit.description or ""
        manufacturer = _MANUFACTURER.search(description)
        total_grams, package_count = extract_package_contents(hit.name, description)
        return ProductInfo(
            name=hit.name,
            manufacturer=(manufacturer[1].strip() or None) if manufacturer else None,
            total_grams=total_grams,
            package_count=package_count,
        )
