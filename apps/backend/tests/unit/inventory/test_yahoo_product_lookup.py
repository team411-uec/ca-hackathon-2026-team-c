"""Yahoo!ショッピング商品検索クライアント（出口アダプタ）のテスト（issue #23）。"""

from collections.abc import Mapping

import httpx
import pytest

from server.modules.inventory.adapters.outbound.yahoo_product_lookup import (
    YahooProductLookup,
)
from server.modules.inventory.ports import ProductLookupError


def _client_with_response(
    response_json: Mapping[str, object], status_code: int = 200
) -> httpx.AsyncClient:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=response_json)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


# JANコードが一致する商品があれば、商品名・メーカー・価格・画像URLを組み立てて返す
async def test_find_by_jan_returns_product_on_hit() -> None:
    response_json = {
        "hits": [
            {
                "name": "伊藤園 おーいお茶 緑茶 2L",
                "price": 198,
                "image": {"medium": "https://example.com/image.jpg"},
                "brand": {"name": "伊藤園"},
            }
        ]
    }
    client = _client_with_response(response_json)
    lookup = YahooProductLookup(client=client, app_id="dummy-app-id")

    result = await lookup.find_by_jan("4902220770318")

    assert result is not None
    assert result.name == "伊藤園 おーいお茶 緑茶 2L"
    assert result.maker == "伊藤園"
    assert result.price == 198
    assert result.image_url == "https://example.com/image.jpg"


# ヒットが0件のときは、例外ではなくNoneを返す
async def test_find_by_jan_returns_none_when_no_hits() -> None:
    client = _client_with_response({"hits": []})
    lookup = YahooProductLookup(client=client, app_id="dummy-app-id")

    result = await lookup.find_by_jan("0000000000000")

    assert result is None


# Yahoo!側の通信障害（5xx）は、呼び出し元が検知できるよう ProductLookupError にする
async def test_find_by_jan_raises_lookup_error_on_http_error() -> None:
    client = _client_with_response({}, status_code=500)
    lookup = YahooProductLookup(client=client, app_id="dummy-app-id")

    with pytest.raises(ProductLookupError):
        await lookup.find_by_jan("4902220770318")


# 呼び出し時に、JANコードとアプリIDがクエリパラメータとして渡る
async def test_find_by_jan_sends_jan_code_and_app_id_as_query_params() -> None:
    captured: dict[str, httpx.Request] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        return httpx.Response(200, json={"hits": []})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    lookup = YahooProductLookup(client=client, app_id="dummy-app-id")

    await lookup.find_by_jan("4902220770318")

    params = captured["request"].url.params
    assert params["jan_code"] == "4902220770318"
    assert params["appid"] == "dummy-app-id"
