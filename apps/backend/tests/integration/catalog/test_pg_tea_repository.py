"""PostgreSQL の茶葉 repository（PgTeaRepository）の統合テスト。

- ローカルの Supabase は他の作業と共有しているので、ユーザーIDと茶葉の名前に毎回新しい値を使い、
  テストごとにトランザクションを rollback して何も残さない
- 共有の茶葉はほかの作業でも入るので、検索語には毎回作る一意な文字列（TOKEN）を含める
- 未実装のモジュールは各テストの中で import する（収集エラーでほかのテストを止めないため）
"""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

import pytest
from psycopg import AsyncConnection

from server.shared.db import Connection

pytestmark = pytest.mark.integration


async def _insert_user(connection: Connection, user_id: UUID) -> None:
    """teas.owner_user_id の外部キー先として、auth.users と public.users に行を作る。"""
    await connection.execute(
        """
        INSERT INTO auth.users (id, aud, role, is_anonymous)
        VALUES (%s, 'authenticated', 'authenticated', TRUE)
        """,
        (user_id,),
    )
    await connection.execute("INSERT INTO public.users (id) VALUES (%s)", (user_id,))


async def _insert_tea(
    connection: Connection,
    *,
    name: str,
    owner_user_id: UUID | None,
    maker: str | None = None,
    tags: list[str] | None = None,
) -> UUID:
    """テストの準備として、teas に1行を SQL で直接入れて ID を返す。"""
    cursor = await connection.execute(
        """
        INSERT INTO public.teas (owner_user_id, name, maker, form, tags)
        VALUES (%s, %s, %s, 'teabag', %s)
        RETURNING id
        """,
        (owner_user_id, name, maker, tags or []),
    )
    row = await cursor.fetchone()
    assert row is not None
    tea_id = row[0]
    assert isinstance(tea_id, UUID)
    return tea_id


def _run_in_rolled_back_transaction(
    database_url: str, scenario: Callable[[Connection], Awaitable[None]]
) -> None:
    """1つの接続のトランザクションで scenario を流し、成功・失敗に関係なく rollback する。"""

    async def run() -> None:
        async with await AsyncConnection.connect(database_url) as connection:
            try:
                await scenario(connection)
            finally:
                await connection.rollback()

    asyncio.run(run())


def _token() -> str:
    """ほかのテスト・作業のデータと重ならない、検索用の一意な文字列。"""
    return f"tok{uuid4().hex[:12]}"


def test_create_private_saves_row_owned_by_user(database_url: str) -> None:
    # 手入力の茶葉は owner_user_id を付けて teas に保存され、入力した値がそのまま返る。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.domain.tea import NewTea

    owner = uuid4()
    draft = NewTea(
        name=f"{_token()} 祖母のブレンド",
        form="leaf",
        maker="自家製",
        jan_code="12345678",
        net_weight_g=50.0,
        pieces_per_package=None,
        flavor_type="none",
        elevation_m=0,
        rarity=3,
        body=2,
        astringency=1,
        sweetness=3,
        has_tips=True,
        caffeine_mg=0.0,
        brew_temp_c=100,
        brew_time_sec=180,
        leaf_g_per_cup=2.5,
        recommended_styles=("straight",),
        tags=("ブレンド", "自家製"),
        description="手書きのラベル",
    )

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, owner)
        repository = PgTeaRepository(connection)

        tea = await repository.create_private(owner, draft)
        cursor = await connection.execute(
            "SELECT owner_user_id, name, form, tags FROM public.teas WHERE id = %s",
            (tea.id,),
        )

        assert tea.owner_user_id == owner
        assert (tea.name, tea.form, tea.maker, tea.jan_code) == (
            draft.name,
            "leaf",
            "自家製",
            "12345678",
        )
        assert (tea.net_weight_g, tea.pieces_per_package, tea.flavor_type) == (50.0, None, "none")
        assert (tea.elevation_m, tea.rarity, tea.has_tips, tea.caffeine_mg) == (0, 3, True, 0.0)
        assert (tea.body, tea.astringency, tea.sweetness) == (2, 1, 3)
        assert (tea.brew_temp_c, tea.brew_time_sec, tea.leaf_g_per_cup) == (100, 180, 2.5)
        assert tea.recommended_styles == ("straight",)
        assert tea.tags == ("ブレンド", "自家製")
        assert tea.description == "手書きのラベル"
        assert await cursor.fetchone() == (owner, draft.name, "leaf", ["ブレンド", "自家製"])

    _run_in_rolled_back_transaction(database_url, scenario)


def test_get_returns_saved_tea_with_same_values(database_url: str) -> None:
    # 作った茶葉を ID で読み直すと、作ったときと同じ値が返る。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.domain.tea import NewTea

    owner = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, owner)
        repository = PgTeaRepository(connection)
        created = await repository.create_private(
            owner,
            NewTea(name=f"{_token()} 読み直し", form="teabag", tags=("a",), net_weight_g=2.0),
        )

        assert await repository.get(created.id) == created

    _run_in_rolled_back_transaction(database_url, scenario)


def test_get_returns_none_for_unknown_id(database_url: str) -> None:
    # 存在しない ID は None を返す。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    async def scenario(connection: Connection) -> None:
        assert await PgTeaRepository(connection).get(uuid4()) is None

    _run_in_rolled_back_transaction(database_url, scenario)


def test_search_visible_excludes_other_users_private_teas(database_url: str) -> None:
    # 検索結果には共有の茶葉と閲覧者の専用茶葉だけが入り、他人の専用茶葉は入らない（完了条件）。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    me, other = uuid4(), uuid4()
    token = _token()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, me)
        await _insert_user(connection, other)
        shared = await _insert_tea(connection, name=f"{token} 共有", owner_user_id=None)
        mine = await _insert_tea(connection, name=f"{token} 自分用", owner_user_id=me)
        await _insert_tea(connection, name=f"{token} 他人用", owner_user_id=other)

        found = await PgTeaRepository(connection).search_visible(me, token)

        assert {tea.id for tea in found} == {shared, mine}

    _run_in_rolled_back_transaction(database_url, scenario)


def test_search_visible_matches_name_maker_and_tag_partially(database_url: str) -> None:
    # 名前・メーカー・タグのどれかに部分一致すれば返し、どれにも一致しなければ返さない。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    me = uuid4()
    token = _token()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, me)
        by_name = await _insert_tea(connection, name=f"前{token}後", owner_user_id=me)
        by_maker = await _insert_tea(
            connection, name="名前は無関係", maker=f"{token}商会", owner_user_id=me
        )
        by_tag = await _insert_tea(
            connection, name="名前は無関係", tags=["春摘み", f"x{token}x"], owner_user_id=me
        )
        await _insert_tea(connection, name="一致しない", maker="別の会社", owner_user_id=me)

        found = await PgTeaRepository(connection).search_visible(me, token)

        assert {tea.id for tea in found} == {by_name, by_maker, by_tag}

    _run_in_rolled_back_transaction(database_url, scenario)


def test_search_visible_ignores_letter_case(database_url: str) -> None:
    # 英字の大文字・小文字を区別せずに一致させる。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    me = uuid4()
    token = _token()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, me)
        tea_id = await _insert_tea(connection, name=f"Earl Grey {token.upper()}", owner_user_id=me)

        found = await PgTeaRepository(connection).search_visible(me, f"earl grey {token}")

        assert [tea.id for tea in found] == [tea_id]

    _run_in_rolled_back_transaction(database_url, scenario)


@pytest.mark.parametrize("wildcard", ["%", "_", "\\"])
def test_search_visible_treats_like_wildcards_as_plain_text(
    database_url: str, wildcard: str
) -> None:
    # 検索語の % と _ は LIKE のワイルドカードとして扱わず、文字そのものとして探す。
    # LIKE のエスケープ文字（バックスラッシュ）も、文字そのものとして探す。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    me = uuid4()
    token = _token()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, me)
        literal = await _insert_tea(connection, name=f"{token}{wildcard}off", owner_user_id=me)
        await _insert_tea(connection, name=f"{token}Xoff", owner_user_id=me)

        found = await PgTeaRepository(connection).search_visible(me, f"{token}{wildcard}")

        assert [tea.id for tea in found] == [literal]

    _run_in_rolled_back_transaction(database_url, scenario)


def test_search_visible_without_query_lists_shared_and_own_only(database_url: str) -> None:
    # 検索語が None なら絞り込まず、共有の茶葉と自分の専用茶葉をすべて返す。
    # 他人の専用茶葉は返さない。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    me, other = uuid4(), uuid4()
    token = _token()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, me)
        await _insert_user(connection, other)
        shared = await _insert_tea(connection, name=f"{token} 共有", owner_user_id=None)
        mine = await _insert_tea(connection, name=f"{token} 自分用", owner_user_id=me)
        others = await _insert_tea(connection, name=f"{token} 他人用", owner_user_id=other)

        found = await PgTeaRepository(connection).search_visible(me, None)
        found_ids = {tea.id for tea in found}

        assert {shared, mine} <= found_ids
        assert others not in found_ids
        # 共有の茶葉はほかの作業でも入るので、全件の所有者が「共有か自分」であることも確かめる
        assert {tea.owner_user_id for tea in found} <= {None, me}

    _run_in_rolled_back_transaction(database_url, scenario)


def test_created_private_tea_is_not_found_by_other_user_search(database_url: str) -> None:
    # create_private で作った茶葉は、本人の検索には出て、他人の検索には出ない。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.domain.tea import NewTea

    me, other = uuid4(), uuid4()
    token = _token()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, me)
        await _insert_user(connection, other)
        repository = PgTeaRepository(connection)
        created = await repository.create_private(me, NewTea(name=f"{token} 内緒", form="leaf"))

        mine = await repository.search_visible(me, token)
        others = await repository.search_visible(other, token)

        assert [tea.id for tea in mine] == [created.id]
        assert others == []

    _run_in_rolled_back_transaction(database_url, scenario)


def test_create_private_without_users_row_raises_owner_not_found(database_url: str) -> None:
    # public.users に行がない（GET /v1/me を呼ぶ前の）ユーザーで作ろうとすると、
    # 外部キー違反をそのまま出さず、ドメインの例外 TeaOwnerNotFound にする。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.domain.tea import NewTea, TeaOwnerNotFound

    stranger = uuid4()

    async def scenario(connection: Connection) -> None:
        with pytest.raises(TeaOwnerNotFound):
            await PgTeaRepository(connection).create_private(
                stranger, NewTea(name=f"{_token()}のブレンド", form="leaf")
            )

    _run_in_rolled_back_transaction(database_url, scenario)


# JAN が一致する共有の茶葉があれば、Tea を返す（issue #72）
def test_find_by_jan_returns_shared_tea_on_match(database_url: str) -> None:
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    jan_code = f"{uuid4().int % 10**13:013d}"

    async def scenario(connection: Connection) -> None:
        tea_id = await _insert_tea(
            connection, name=f"{_token()} 伊藤園 おーいお茶", owner_user_id=None
        )
        await connection.execute(
            "UPDATE public.teas SET jan_code = %s, maker = '伊藤園' WHERE id = %s",
            (jan_code, tea_id),
        )
        repository = PgTeaRepository(connection)

        result = await repository.find_by_jan(jan_code)

        assert result is not None
        assert result.id == tea_id
        assert result.maker == "伊藤園"

    _run_in_rolled_back_transaction(database_url, scenario)


# JAN が一致する茶葉が無ければ、None を返す（issue #72）
def test_find_by_jan_returns_none_when_no_match(database_url: str) -> None:
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    async def scenario(connection: Connection) -> None:
        repository = PgTeaRepository(connection)

        result = await repository.find_by_jan(f"{uuid4().int % 10**13:013d}")

        assert result is None

    _run_in_rolled_back_transaction(database_url, scenario)


# JAN が一致しても、専用茶葉（owner_user_id 設定済み）は対象にしない（issue #72）
def test_find_by_jan_ignores_owned_tea(database_url: str) -> None:
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

    jan_code = f"{uuid4().int % 10**13:013d}"

    async def scenario(connection: Connection) -> None:
        owner = uuid4()
        await _insert_user(connection, owner)
        tea_id = await _insert_tea(connection, name=f"{_token()} 専用の茶葉", owner_user_id=owner)
        await connection.execute(
            "UPDATE public.teas SET jan_code = %s WHERE id = %s", (jan_code, tea_id)
        )
        repository = PgTeaRepository(connection)

        result = await repository.find_by_jan(jan_code)

        assert result is None

    _run_in_rolled_back_transaction(database_url, scenario)
