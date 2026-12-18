from decimal import Decimal

import httpx
import pytest
from hypothesis import given
from hypothesis import strategies as st
from server.modules.inventory.adapters.outbound.yahoo_product_lookup import YahooProductLookup

from server.modules.inventory.ports import ProductInfo, ProductLookup


@pytest.mark.parametrize(
    ("hits", "expected"),
    [
        (
            [{"name": "アールグレイ 20袋", "description": "内容量：50g"}],
            ProductInfo("アールグレイ 20袋", None, Decimal("50"), 20),
        ),
        ([], None),
        (
            [{"name": "アッサム", "description": "濃厚な紅茶", "brand": {"name": "紅茶ブランド"}}],
            ProductInfo("アッサム", None, None, None),
        ),
    ],
)
async def test_lookup_maps_search_results(hits, expected):
    # 商品あり、検索結果ゼロ、内容量不明を区別し、取得済みの商品名を保持する。
    jan_code = "4905524535815"

    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.scheme == "https"
        assert request.url.host == "shopping.yahooapis.jp"
        assert request.url.path == "/ShoppingWebService/V3/itemSearch"
        assert request.url.params["appid"] == "test-client-id"
        assert request.url.params["jan_code"] == jan_code
        return httpx.Response(200, json={"hits": hits})

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        lookup: ProductLookup = YahooProductLookup(client=client, client_id="test-client-id")
        assert await lookup.lookup(jan_code) == expected


@given(prefix=st.sampled_from(["04", "05", "06", "07", "08", "09"]))
async def test_lookup_preserves_leading_zero(prefix):
    # チェックデジット付きの JAN を検索し、先頭のゼロが HTTP パラメータに残ることを確認する。
    digits = prefix + "1234567890"
    weighted_sum = sum(int(digit) * (1 if i % 2 == 0 else 3) for i, digit in enumerate(digits))
    jan_code = digits + str(-weighted_sum % 10)

    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url.params["jan_code"] == jan_code
        return httpx.Response(200, json={"hits": []})

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        lookup: ProductLookup = YahooProductLookup(client=client, client_id="test-client-id")
        assert await lookup.lookup(jan_code) is None


async def test_lookup_accepts_valid_eight_digit_jan_code():
    # チェックデジットが正しい短縮 JAN も検索に使える。
    jan_code = "49012347"

    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url.params["jan_code"] == jan_code
        return httpx.Response(200, json={"hits": []})

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        lookup: ProductLookup = YahooProductLookup(client=client, client_id="test-client-id")
        assert await lookup.lookup(jan_code) is None


@pytest.mark.parametrize(
    "jan_code",
    [
        pytest.param("", id="empty"),
        pytest.param("4901234", id="too-short"),
        pytest.param("490123470", id="nine-digits"),
        pytest.param("490552453581", id="twelve-digits"),
        pytest.param("49055245358150", id="too-long"),
        pytest.param("490552453581A", id="letter"),
        pytest.param("４９０５５２４５３５８１５", id="full-width-digits"),
        pytest.param("4905524535815 ", id="trailing-space"),
        pytest.param("49012348", id="invalid-eight-digit-checksum"),
        pytest.param("4905524535816", id="invalid-thirteen-digit-checksum"),
    ],
)
async def test_lookup_rejects_invalid_jan_code_before_http_request(jan_code):
    # 桁数・文字種・チェックデジットが不正な場合は、検索リクエストを送らない。
    def respond(_request: httpx.Request) -> httpx.Response:
        pytest.fail("不正な JAN コードで HTTP リクエストが送信された")

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        lookup: ProductLookup = YahooProductLookup(client=client, client_id="test-client-id")
        with pytest.raises(ValueError, match="JAN"):
            await lookup.lookup(jan_code)


@pytest.mark.parametrize("status_code", [429, 500])
async def test_lookup_propagates_http_error(status_code):
    # 利用制限やサーバー障害では、呼び出し元が HTTP ステータスを確認できる。
    def respond(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code)

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        lookup: ProductLookup = YahooProductLookup(client=client, client_id="test-client-id")
        with pytest.raises(httpx.HTTPStatusError) as error:
            await lookup.lookup("4905524535815")

    assert error.value.response.status_code == status_code


async def test_lookup_propagates_read_timeout():
    # 応答の読み取りがタイムアウトした場合、呼び出し元に例外が伝わる。
    def respond(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("read timed out", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        lookup: ProductLookup = YahooProductLookup(client=client, client_id="test-client-id")
        with pytest.raises(httpx.ReadTimeout):
            await lookup.lookup("4905524535815")
