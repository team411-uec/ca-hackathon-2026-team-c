"""Yahoo!ショッピング商品検索API（出口アダプタ）。issue #23。"""

import httpx

from server.modules.inventory.domain.product import Product
from server.modules.inventory.ports import ProductLookupError

ITEM_SEARCH_URL = "https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch"


class YahooProductLookup:
    def __init__(self, client: httpx.AsyncClient, app_id: str) -> None:
        self._client = client
        self._app_id = app_id

    async def find_by_jan(self, jan_code: str) -> Product | None:
        try:
            response = await self._client.get(
                ITEM_SEARCH_URL,
                params={"appid": self._app_id, "jan_code": jan_code},
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            raise ProductLookupError(str(error)) from error

        hits = response.json().get("hits", [])
        if not hits:
            return None

        item = hits[0]
        image = item.get("image") or {}
        brand = item.get("brand") or {}
        return Product(
            name=item["name"],
            maker=brand.get("name"),
            price=item.get("price"),
            image_url=image.get("medium"),
        )
