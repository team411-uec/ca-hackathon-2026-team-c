"""GET /v1/teas・POST /v1/teas・GET /v1/teas/{tea_id} の HTTP レベルのテスト。

DB と認証は偽物に差し替える
（tests/unit/auth/test_auth_http.py と同じく dependency_overrides を使う）。
認証済みユーザーは get_current_user_id を差し替えて決める。
JWT の検証そのものは auth のテストに任せる。
"""

import asyncio
import dataclasses
import json
from collections.abc import AsyncIterator, Iterator
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.main import create_app
from server.modules.catalog.ports import CatalogAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Connection, get_db
from tests.fakes.catalog import (
    FakeRatingRepository,
    FakeTeaRepository,
    OwnerMissingRatingRepository,
    OwnerMissingTeaRepository,
    make_tea,
)

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


@dataclasses.dataclass
class TeasApi:
    """テストから使う HTTP クライアントと、偽の repository・ログイン中のユーザーの切り替え。"""

    client: TestClient
    repository: FakeTeaRepository
    ratings: FakeRatingRepository
    current_user: dict[str, UUID]

    def login_as(self, user_id: UUID) -> None:
        """以降のリクエストを、user_id のユーザーとして送る。"""
        self.current_user["id"] = user_id


@pytest.fixture
def teas_api() -> Iterator[TeasApi]:
    """DB・認証・catalog のアダプタを偽物に差し替えたアプリを作る。最初は ME でログインしている。"""
    test_app = create_app()
    repository = FakeTeaRepository()
    ratings = FakeRatingRepository()
    # CatalogAdapters に teas・ratings
    # （接続を受け取ってそれぞれの repository を返す関数）を足す予定。
    # 未実装のうちは型検査で落ちないよう、キーワード引数を辞書で渡す。
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: repository,
        "ratings": lambda _connection: ratings,
    }
    test_app.state.catalog = CatalogAdapters(**adapter_fields)
    current_user = {"id": ME}

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    test_app.dependency_overrides[get_current_user_id] = lambda: current_user["id"]

    with TestClient(
        test_app,
        backend_options={"loop_factory": asyncio.SelectorEventLoop},
    ) as client:
        yield TeasApi(
            client=client, repository=repository, ratings=ratings, current_user=current_user
        )


@pytest.fixture
def anonymous_client() -> Iterator[TestClient]:
    """認証を差し替えない（Authorization ヘッダーがなければ 401 になる）アプリ。"""
    test_app = create_app()
    repository = FakeTeaRepository()
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: repository,
        "ratings": lambda _connection: FakeRatingRepository(),
    }
    test_app.state.catalog = CatalogAdapters(**adapter_fields)

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db

    with TestClient(
        test_app,
        backend_options={"loop_factory": asyncio.SelectorEventLoop},
    ) as client:
        yield client


def _create(api: TeasApi, body: dict[str, object]) -> Any:
    """POST /v1/teas を送り、レスポンスを返す。"""
    return api.client.post("/v1/teas", json=body)


# ---------------------------------------------------------------------------
# 構成
# ---------------------------------------------------------------------------


def test_catalog_adapters_has_teas_factory_field() -> None:
    # main.py が組み立てる CatalogAdapters に、茶葉の repository を作る teas がある。
    field_names = {field.name for field in dataclasses.fields(CatalogAdapters)}

    assert "teas" in field_names


# ---------------------------------------------------------------------------
# 認証
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/v1/teas?q=x"),
        ("POST", "/v1/teas"),
        ("GET", f"/v1/teas/{uuid4()}"),
    ],
)
def test_teas_endpoints_require_authentication(
    anonymous_client: TestClient, method: str, path: str
) -> None:
    # Authorization ヘッダーがなければ、どの茶葉の API も 401 を返す。
    response = anonymous_client.request(method, path, json={"name": "x", "form": "leaf"})

    assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /v1/teas?q=
# ---------------------------------------------------------------------------


def test_search_returns_shared_and_own_teas_but_not_others(teas_api: TeasApi) -> None:
    # 共有の茶葉と自分専用の茶葉は検索に出て、他人の専用茶葉は出ない（完了条件）。
    shared = make_tea(name="アールグレイ", owner_user_id=None, maker="共有紅茶")
    mine = make_tea(name="自家製アールグレイ", owner_user_id=ME)
    others = make_tea(name="他人のアールグレイ", owner_user_id=OTHER)
    for tea in (shared, mine, others):
        teas_api.repository.add(tea)

    response = teas_api.client.get("/v1/teas", params={"q": "アールグレイ"})

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert {item["id"] for item in body} == {str(shared.id), str(mine.id)}


def test_search_response_item_has_tea_fields(teas_api: TeasApi) -> None:
    # 検索結果の1件には、一覧に出す名前・メーカー・形態・タグと、所有者（共有なら null）が入る。
    shared = make_tea(
        name="ダージリン", owner_user_id=None, maker="紅茶堂", form="leaf", tags=("春摘み",)
    )
    teas_api.repository.add(shared)

    response = teas_api.client.get("/v1/teas", params={"q": "ダージリン"})

    assert response.status_code == 200
    [item] = response.json()
    assert item["id"] == str(shared.id)
    assert item["owner_user_id"] is None
    assert item["name"] == "ダージリン"
    assert item["maker"] == "紅茶堂"
    assert item["form"] == "leaf"
    assert item["tags"] == ["春摘み"]


def test_search_matches_maker_and_tag(teas_api: TeasApi) -> None:
    # 名前だけでなく、メーカーやタグに一致する茶葉も返す。
    by_maker = make_tea(name="ブレンドA", owner_user_id=None, maker="ヒマラヤ商会")
    by_tag = make_tea(name="ブレンドB", owner_user_id=ME, tags=("ヒマラヤ",))
    unrelated = make_tea(name="ブレンドC", owner_user_id=None, maker="別の会社")
    for tea in (by_maker, by_tag, unrelated):
        teas_api.repository.add(tea)

    response = teas_api.client.get("/v1/teas", params={"q": "ヒマラヤ"})

    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == {str(by_maker.id), str(by_tag.id)}


def test_search_passes_authenticated_user_and_trimmed_query(teas_api: TeasApi) -> None:
    # 認証済みユーザーを閲覧者として、前後の空白を除いた検索語で探す。
    teas_api.login_as(OTHER)

    response = teas_api.client.get("/v1/teas", params={"q": "  ウバ  "})

    assert response.status_code == 200
    assert teas_api.repository.search_calls == [(OTHER, "ウバ")]


@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "   "}])
def test_search_without_query_lists_all_visible_teas(
    teas_api: TeasApi, params: dict[str, str]
) -> None:
    # q がない・空・空白だけのときは 200 で、見える茶葉をすべて返す（他人の専用茶葉は除く）。
    shared = make_tea(name="セイロン", owner_user_id=None)
    mine = make_tea(name="マイブレンド", owner_user_id=ME)
    others = make_tea(name="ヒミツブレンド", owner_user_id=OTHER)
    for tea in (shared, mine, others):
        teas_api.repository.add(tea)

    response = teas_api.client.get("/v1/teas", params=params)

    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == {str(shared.id), str(mine.id)}


def test_search_returns_empty_list_when_nothing_matches(teas_api: TeasApi) -> None:
    # 一致する茶葉がなければ、404 ではなく 200 と空の配列を返す。
    teas_api.repository.add(make_tea(name="アッサム", owner_user_id=None))

    response = teas_api.client.get("/v1/teas", params={"q": "存在しない名前"})

    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# POST /v1/teas
# ---------------------------------------------------------------------------


def test_create_with_required_fields_only_returns_201_owned_by_me(teas_api: TeasApi) -> None:
    # 必須項目（名前・形態）だけで作れて、所有者は自分になり、任意項目は空で返る。
    response = _create(teas_api, {"name": "祖母のブレンド", "form": "leaf"})

    assert response.status_code == 201
    body = response.json()
    assert body["owner_user_id"] == str(ME)
    assert body["name"] == "祖母のブレンド"
    assert body["form"] == "leaf"
    assert body["maker"] is None
    assert body["jan_code"] is None
    assert body["tags"] == []
    assert body["recommended_styles"] == []
    UUID(body["id"])
    [(owner, draft)] = teas_api.repository.created
    assert owner == ME
    assert (draft.name, draft.form) == ("祖母のブレンド", "leaf")


def test_create_with_all_fields_echoes_every_value(teas_api: TeasApi) -> None:
    # 任意項目をすべて入れたとき、保存した値がそのままレスポンスに返る。
    body: dict[str, object] = {
        "name": "ホテルのアメニティ",
        "form": "teabag",
        "maker": "ホテル紅茶",
        "jan_code": "4901234567894",
        "net_weight_g": 2.0,
        "pieces_per_package": 1,
        "flavor_type": "flavoured",
        "flavor_name": "ベルガモット",
        "origin_country": "スリランカ",
        "origin_region": "ウバ",
        "elevation_m": 1500,
        "liquor_color": "明るい赤褐色",
        "mouthfeel": "すっきり",
        "rarity": 2,
        "body": 3,
        "astringency": 1,
        "sweetness": 2,
        "seasonal_flush": "クオリティシーズン",
        "has_tips": False,
        "caffeine_mg": 30.0,
        "brew_temp_c": 95,
        "brew_time_sec": 180,
        "leaf_g_per_cup": 2.5,
        "recommended_styles": ["straight", "milk"],
        "tags": ["アールグレイ", "旅先"],
        "description": "旅行先でもらった1袋",
    }

    response = _create(teas_api, body)

    assert response.status_code == 201
    created = response.json()
    assert created["owner_user_id"] == str(ME)
    for key, value in body.items():
        assert created[key] == value, key


def test_create_trims_name(teas_api: TeasApi) -> None:
    # 名前の前後の空白は取り除いて保存する。
    response = _create(teas_api, {"name": "  アッサム  ", "form": "leaf"})

    assert response.status_code == 201
    assert response.json()["name"] == "アッサム"


def test_created_tea_is_hidden_from_other_users(teas_api: TeasApi) -> None:
    # 手入力で作った茶葉は、本人の検索・詳細には出て、他人の検索には出ず詳細は 404（完了条件）。
    created = _create(teas_api, {"name": "内緒のブレンド", "form": "leaf"}).json()
    tea_id = created["id"]

    mine_search = teas_api.client.get("/v1/teas", params={"q": "内緒"})
    mine_detail = teas_api.client.get(f"/v1/teas/{tea_id}")
    teas_api.login_as(OTHER)
    others_search = teas_api.client.get("/v1/teas", params={"q": "内緒"})
    others_detail = teas_api.client.get(f"/v1/teas/{tea_id}")

    assert [item["id"] for item in mine_search.json()] == [tea_id]
    assert mine_detail.status_code == 200
    assert others_search.status_code == 200
    assert others_search.json() == []
    assert others_detail.status_code == 404


def test_create_before_me_creates_users_row_is_401(teas_api: TeasApi) -> None:
    # GET /v1/me を呼ぶ前で public.users の行がないユーザーが茶葉を作ろうとしたときは、
    # 外部キー違反の 500 ではなく、GET /v1/me と同じ 401（Bearer）を返し、茶葉は残らない。
    repository = OwnerMissingTeaRepository()
    app = cast(FastAPI, teas_api.client.app)
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: repository,
        "ratings": lambda _connection: teas_api.ratings,
    }
    app.state.catalog = CatalogAdapters(**adapter_fields)

    response = _create(teas_api, {"name": "祖母のブレンド", "form": "leaf"})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert len(repository.created) == 1
    assert repository.teas == {}


def test_create_rejects_owner_user_id_in_body(teas_api: TeasApi) -> None:
    # 所有者はサーバーが決める。
    # 本文で owner_user_id を送って、共有の茶葉や他人の茶葉を作ることはできない。
    for owner in (None, str(OTHER)):
        response = _create(teas_api, {"name": "乗っ取り", "form": "leaf", "owner_user_id": owner})

        assert response.status_code == 422
    assert teas_api.repository.created == []


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        ({"form": "leaf"}, "名前がない"),
        ({"name": "x"}, "形態がない"),
        ({"name": None, "form": "leaf"}, "名前が null"),
        ({"name": "", "form": "leaf"}, "名前が空"),
        ({"name": "   ", "form": "leaf"}, "名前が空白だけ"),
        ({"name": "　", "form": "leaf"}, "名前が全角空白だけ"),
        ({"name": "x", "form": "powder"}, "形態が teabag・leaf 以外"),
        ({"name": "x", "form": ""}, "形態が空"),
        ({"name": "x", "form": "leaf", "flavor_type": "smoky"}, "フレーバー分類が範囲外"),
        ({"name": "x", "form": "leaf", "tags": "アールグレイ"}, "タグが配列でない"),
        ({"name": "x", "form": "leaf", "unknown_field": 1}, "知らない項目"),
    ],
)
def test_create_rejects_missing_or_invalid_fields(
    teas_api: TeasApi, body: dict[str, object], reason: str
) -> None:
    # 必須項目の欠落や不正な値は 422 にして、茶葉を作らない。
    response = _create(teas_api, body)

    assert response.status_code == 422, reason
    assert teas_api.repository.created == [], reason


@pytest.mark.parametrize("flavor_type", ["flavoured", "scented", "none"])
def test_create_accepts_each_flavor_type(teas_api: TeasApi, flavor_type: str) -> None:
    # フレーバー分類は flavoured・scented・none のどれでも受け付ける。
    response = _create(teas_api, {"name": "x", "form": "teabag", "flavor_type": flavor_type})

    assert response.status_code == 201
    assert response.json()["flavor_type"] == flavor_type


# 境界値：(項目, 受け付ける値, 拒否する値)。docs/er.md・マイグレーションの CHECK 制約に合わせる。
# DB の int 列（PostgreSQL の integer）に入る最大値。
# これを超える整数は、DB で 500 になる前に 422 にする（#124）
INT_MAX = 2**31 - 1

BOUNDARIES: list[tuple[str, list[object], list[object]]] = [
    # JAN コードは 8 桁か 13 桁の数字
    (
        "jan_code",
        ["12345678", "4901234567894"],
        ["1234567", "123456789", "490123456789", "49012345678945", "1234567a", ""],
    ),
    # 内容量は 0 より大きい
    ("net_weight_g", [0.1, 1, 100], [0, -0.1, -1]),
    # 入数は 1 以上
    ("pieces_per_package", [1, 2, INT_MAX], [0, -1, INT_MAX + 1]),
    # 標高は 0 以上
    ("elevation_m", [0, 1, INT_MAX], [-1, INT_MAX + 1]),
    # レア度は 1〜3
    ("rarity", [1, 2, 3], [0, 4]),
    # コクは 1〜3（issue #113）
    ("body", [1, 2, 3], [0, 4]),
    # 渋みは 1〜3（issue #113）
    ("astringency", [1, 2, 3], [0, 4]),
    # 甘みは 1〜3（issue #113）
    ("sweetness", [1, 2, 3], [0, 4]),
    # カフェイン量は 0 以上
    ("caffeine_mg", [0, 0.1], [-0.1, -1]),
    # 湯温は 0〜100 ℃
    ("brew_temp_c", [0, 1, 99, 100], [-1, 101]),
    # 蒸らし時間は 1 秒以上
    ("brew_time_sec", [1, 2, INT_MAX], [0, -1, INT_MAX + 1]),
    # 1杯分の量は 0 より大きい
    ("leaf_g_per_cup", [0.1, 2.5], [0, -0.1]),
]

ACCEPTED_CASES = [
    pytest.param(field, value, id=f"{field}={value!r}")
    for field, accepted, _rejected in BOUNDARIES
    for value in accepted
]
REJECTED_CASES = [
    pytest.param(field, value, id=f"{field}={value!r}")
    for field, _accepted, rejected in BOUNDARIES
    for value in rejected
]


@pytest.mark.parametrize(("field", "value"), ACCEPTED_CASES)
def test_create_accepts_values_on_and_inside_boundaries(
    teas_api: TeasApi, field: str, value: object
) -> None:
    # 範囲の境界ちょうどと内側の値は受け付けて、そのまま保存する。
    response = _create(teas_api, {"name": "x", "form": "leaf", field: value})

    assert response.status_code == 201
    assert response.json()[field] == value


@pytest.mark.parametrize(("field", "value"), REJECTED_CASES)
def test_create_rejects_values_outside_boundaries(
    teas_api: TeasApi, field: str, value: object
) -> None:
    # 範囲の外側の値は 422 にして、茶葉を作らない。
    response = _create(teas_api, {"name": "x", "form": "leaf", field: value})

    assert response.status_code == 422
    assert teas_api.repository.created == []


# ---------------------------------------------------------------------------
# GET /v1/teas/{tea_id}
# ---------------------------------------------------------------------------


def test_detail_returns_shared_tea(teas_api: TeasApi) -> None:
    # 共有の茶葉の詳細は、誰でも 200 で取れる。
    shared = make_tea(name="キーマン", owner_user_id=None, maker="祁門茶廠", form="leaf")
    teas_api.repository.add(shared)

    response = teas_api.client.get(f"/v1/teas/{shared.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(shared.id)
    assert body["owner_user_id"] is None
    assert (body["name"], body["maker"], body["form"]) == ("キーマン", "祁門茶廠", "leaf")


def test_detail_returns_own_private_tea(teas_api: TeasApi) -> None:
    # 自分専用の茶葉の詳細は、本人なら 200 で取れる。
    mine = make_tea(name="マイブレンド", owner_user_id=ME)
    teas_api.repository.add(mine)

    response = teas_api.client.get(f"/v1/teas/{mine.id}")

    assert response.status_code == 200
    assert response.json()["owner_user_id"] == str(ME)


def test_detail_of_others_private_tea_is_404(teas_api: TeasApi) -> None:
    # 他人の専用茶葉は、存在しないものとして 404 を返す（api.md の「エラーの返し方」）。
    others = make_tea(name="他人のブレンド", owner_user_id=OTHER)
    teas_api.repository.add(others)

    response = teas_api.client.get(f"/v1/teas/{others.id}")

    assert response.status_code == 404


def test_detail_of_unknown_id_is_404(teas_api: TeasApi) -> None:
    # 存在しない ID は 404 を返す。他人の専用茶葉と区別できない応答にする。
    others = make_tea(name="他人のブレンド", owner_user_id=OTHER)
    teas_api.repository.add(others)

    unknown = teas_api.client.get(f"/v1/teas/{uuid4()}")
    hidden = teas_api.client.get(f"/v1/teas/{others.id}")

    assert unknown.status_code == hidden.status_code == 404
    assert unknown.json() == hidden.json()


def test_detail_with_malformed_id_is_422(teas_api: TeasApi) -> None:
    # UUID でない ID は 422 を返す。
    response = teas_api.client.get("/v1/teas/not-a-uuid")

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# 入力の検査（#124）：DB で 500 になる値を 422 にする
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("field", ["net_weight_g", "caffeine_mg", "leaf_g_per_cup"])
@pytest.mark.parametrize("value", ["Infinity", "-Infinity", "NaN"])
def test_create_rejects_non_finite_numbers(teas_api: TeasApi, field: str, value: str) -> None:
    # 小数の項目に Infinity・-Infinity・NaN を送ったら 422 にして、茶葉を作らない。
    # httpx の json= は NaN を送れないので、本文を手で組み立てる。
    body = json.dumps({"name": "x", "form": "leaf", field: 1.0}).replace("1.0", value)

    response = teas_api.client.post(
        "/v1/teas", content=body, headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert teas_api.repository.created == []


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"name": "a\u0000b", "form": "leaf"}, id="名前"),
        pytest.param({"name": "x", "form": "leaf", "maker": "a\u0000"}, id="メーカー"),
        pytest.param({"name": "x", "form": "leaf", "tags": ["ok", "a\u0000"]}, id="タグの要素"),
    ],
)
def test_create_rejects_nul_character(teas_api: TeasApi, body: dict[str, object]) -> None:
    # 文字列に NUL（\u0000）が入っていたら、PostgreSQL の text に保存できないので 422 にする。
    response = _create(teas_api, body)

    assert response.status_code == 422
    assert teas_api.repository.created == []


def test_search_rejects_nul_character_in_query(teas_api: TeasApi) -> None:
    # 検索語に NUL が入っていたら 422 にして、repository を呼ばない。
    response = teas_api.client.get("/v1/teas", params={"q": "a\u0000b"})

    assert response.status_code == 422
    assert teas_api.repository.search_calls == []


# ---------------------------------------------------------------------------
# PUT /v1/teas/{tea_id}/rating
# ---------------------------------------------------------------------------


def test_rate_tea_saves_stars_and_memo(teas_api: TeasApi) -> None:
    # 星とメモを保存し、保存した値を返す（issue #40）。
    tea = make_tea(name="キーマン", owner_user_id=None)
    teas_api.repository.add(tea)

    response = teas_api.client.put(
        f"/v1/teas/{tea.id}/rating", json={"stars": 3, "memo": "おいしい"}
    )

    assert response.status_code == 200
    body = response.json()
    assert (body["stars"], body["memo"]) == (3, "おいしい")
    assert teas_api.ratings.upsert_calls == [(ME, tea.id, 3, "おいしい")]


def test_rate_tea_allows_omitting_memo(teas_api: TeasApi) -> None:
    # メモは省略できる。
    tea = make_tea(name="キーマン", owner_user_id=None)
    teas_api.repository.add(tea)

    response = teas_api.client.put(f"/v1/teas/{tea.id}/rating", json={"stars": 1})

    assert response.status_code == 200
    assert response.json()["memo"] is None


@pytest.mark.parametrize("stars", [0, 4])
def test_rate_tea_rejects_stars_out_of_range(teas_api: TeasApi, stars: int) -> None:
    # 星は1〜3の範囲外なら422にする（完了条件）。
    tea = make_tea(name="キーマン", owner_user_id=None)
    teas_api.repository.add(tea)

    response = teas_api.client.put(f"/v1/teas/{tea.id}/rating", json={"stars": stars})

    assert response.status_code == 422
    assert teas_api.ratings.upsert_calls == []


@pytest.mark.parametrize("stars", [True, "2", 2.0])
def test_rate_tea_rejects_non_strict_int_stars(teas_api: TeasApi, stars: object) -> None:
    # stars は真偽値・文字列・小数を数値として受け付けない（緩く丸め込まない）。
    tea = make_tea(name="キーマン", owner_user_id=None)
    teas_api.repository.add(tea)

    response = teas_api.client.put(f"/v1/teas/{tea.id}/rating", json={"stars": stars})

    assert response.status_code == 422
    assert teas_api.ratings.upsert_calls == []


def test_rate_tea_rejects_unknown_fields(teas_api: TeasApi) -> None:
    # 知らない項目は黙って無視せず422にする。
    tea = make_tea(name="キーマン", owner_user_id=None)
    teas_api.repository.add(tea)

    response = teas_api.client.put(f"/v1/teas/{tea.id}/rating", json={"stars": 2, "unknown": "x"})

    assert response.status_code == 422
    assert teas_api.ratings.upsert_calls == []


def test_rate_tea_of_unknown_tea_is_404(teas_api: TeasApi) -> None:
    # 存在しない茶葉には404を返す。
    response = teas_api.client.put(f"/v1/teas/{uuid4()}/rating", json={"stars": 2})

    assert response.status_code == 404
    assert teas_api.ratings.upsert_calls == []


def test_rate_tea_of_others_private_tea_is_404(teas_api: TeasApi) -> None:
    # 他人の専用茶葉には404を返す（存在しない茶葉と区別しない）。
    tea = make_tea(name="他人のブレンド", owner_user_id=OTHER)
    teas_api.repository.add(tea)

    response = teas_api.client.put(f"/v1/teas/{tea.id}/rating", json={"stars": 2})

    assert response.status_code == 404
    assert teas_api.ratings.upsert_calls == []


def test_rate_tea_before_me_creates_users_row_is_401(teas_api: TeasApi) -> None:
    # GET /v1/me を呼ぶ前で public.users の行がないユーザーが評価しようとしたときは、
    # 外部キー違反の 500 ではなく、GET /v1/me と同じ 401（Bearer）を返す。
    tea = make_tea(name="キーマン", owner_user_id=None)
    teas_api.repository.add(tea)
    ratings = OwnerMissingRatingRepository()
    app = cast(FastAPI, teas_api.client.app)
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: teas_api.repository,
        "ratings": lambda _connection: ratings,
    }
    app.state.catalog = CatalogAdapters(**adapter_fields)

    response = teas_api.client.put(f"/v1/teas/{tea.id}/rating", json={"stars": 2})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
