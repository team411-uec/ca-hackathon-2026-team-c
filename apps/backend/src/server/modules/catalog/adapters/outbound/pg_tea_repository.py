"""catalog: TeaRepository の PostgreSQL 実装（psycopg の生 SQL）。"""

from decimal import Decimal
from typing import Any
from uuid import UUID

from psycopg.errors import ForeignKeyViolation, UniqueViolation

from server.modules.catalog.domain.tea import (
    FieldEdit,
    NewTea,
    Tea,
    TeaJanCodeTaken,
    TeaOwnerNotFound,
)
from server.shared.db import Connection

# NewTea の項目と同じ順番の、teas の列
_DRAFT_COLUMNS = (
    "name",
    "form",
    "maker",
    "jan_code",
    "net_weight_g",
    "pieces_per_package",
    "flavor_type",
    "flavor_name",
    "origin_country",
    "origin_region",
    "elevation_m",
    "liquor_color",
    "mouthfeel",
    "rarity",
    "body",
    "astringency",
    "sweetness",
    "seasonal_flush",
    "has_tips",
    "caffeine_mg",
    "brew_temp_c",
    "brew_time_sec",
    "leaf_g_per_cup",
    "recommended_styles",
    "tags",
    "description",
)
_NUMERIC_COLUMNS = {"net_weight_g", "caffeine_mg", "leaf_g_per_cup"}
_ARRAY_COLUMNS = {"recommended_styles", "tags"}
_SELECT_COLUMNS = ", ".join(("id", "owner_user_id", *_DRAFT_COLUMNS))

_INSERT = f"""
    insert into public.teas (owner_user_id, {", ".join(_DRAFT_COLUMNS)})
    values (%s, {", ".join("%s" for _ in _DRAFT_COLUMNS)})
    returning {_SELECT_COLUMNS}
"""

_USER_EXISTS = "select 1 from public.users where id = %s"

_INSERT_EDIT = """
    insert into public.tea_edits (tea_id, user_id, field_name, old_value, new_value)
    values (%s, %s, %s, %s, %s)
"""

_GET = f"select {_SELECT_COLUMNS} from public.teas where id = %(tea_id)s"

_VISIBLE = "(owner_user_id is null or owner_user_id = %(viewer_id)s)"
# 名前・メーカー・タグのどれかに部分一致（英字の大文字・小文字は区別しない）
_MATCHES = r"""
    (
        name ilike %(pattern)s escape '\'
        or maker ilike %(pattern)s escape '\'
        or exists (select 1 from unnest(tags) as tag where tag ilike %(pattern)s escape '\')
    )
"""
_ORDER = "order by name, id"
_SEARCH_ALL = f"select {_SELECT_COLUMNS} from public.teas where {_VISIBLE} {_ORDER}"
_SEARCH_MATCHING = (
    f"select {_SELECT_COLUMNS} from public.teas where {_VISIBLE} and {_MATCHES} {_ORDER}"
)


def _like_pattern(query: str) -> str:
    """検索語の \\・%・_ をエスケープし、部分一致の LIKE パターンにする。"""
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _to_tea(row: tuple[Any, ...]) -> Tea:
    """select した1行を Tea にする。numeric は float に、配列はタプルにする。"""
    tea_id, owner_user_id, *values = row
    fields: dict[str, Any] = {}
    for column, value in zip(_DRAFT_COLUMNS, values, strict=True):
        if column in _NUMERIC_COLUMNS and isinstance(value, Decimal):
            value = float(value)
        elif column in _ARRAY_COLUMNS:
            value = tuple(value or ())
        fields[column] = value
    return Tea(id=tea_id, owner_user_id=owner_user_id, **fields)


class PgTeaRepository:
    """リクエストの接続を受け取り、teas を探す・読む・手入力で作る。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def search_visible(self, viewer_id: UUID, query: str | None) -> list[Tea]:
        """共有の茶葉と閲覧者の専用茶葉から、query に部分一致するものを名前順で返す。

        Parameters
        ----------
        viewer_id : UUID
            閲覧者のユーザーID。
        query : str | None
            検索語。None なら絞り込まない。% と _ は文字そのものとして扱う。

        Returns
        -------
        list[Tea]
            名前順（同名なら ID 順）の茶葉。
        """
        if query is None:
            cursor = await self._connection.execute(_SEARCH_ALL, {"viewer_id": viewer_id})
        else:
            cursor = await self._connection.execute(
                _SEARCH_MATCHING, {"viewer_id": viewer_id, "pattern": _like_pattern(query)}
            )
        return [_to_tea(row) for row in await cursor.fetchall()]

    async def get(self, tea_id: UUID) -> Tea | None:
        """ID で茶葉を返す。なければ None。

        Parameters
        ----------
        tea_id : UUID
            茶葉のID。

        Returns
        -------
        Tea | None
            見つかった茶葉。見える範囲は判定しない。
        """
        cursor = await self._connection.execute(_GET, {"tea_id": tea_id})
        row = await cursor.fetchone()
        return None if row is None else _to_tea(row)

    async def create_private(self, owner_user_id: UUID, draft: NewTea) -> Tea:
        """owner_user_id 専用の茶葉を teas に1行作って返す。

        手入力の作成なので、tea_edits・tea_field_sources には書かない。

        Parameters
        ----------
        owner_user_id : UUID
            所有者のユーザーID。
        draft : NewTea
            入力された茶葉の値。

        Returns
        -------
        Tea
            作った茶葉。

        Raises
        ------
        TeaOwnerNotFound
            owner_user_id の public.users の行がない（外部キー違反）。
        """
        # psycopg はタプルを配列にしないので、配列の列はリストにして渡す
        values = [
            list(getattr(draft, column)) if column in _ARRAY_COLUMNS else getattr(draft, column)
            for column in _DRAFT_COLUMNS
        ]
        try:
            cursor = await self._connection.execute(_INSERT, (owner_user_id, *values))
        except ForeignKeyViolation as error:
            raise TeaOwnerNotFound from error
        row = await cursor.fetchone()
        if row is None:  # pragma: no cover - insert ... returning は必ず1行返す
            raise RuntimeError("teas への insert が行を返さなかった")
        return _to_tea(row)

    async def create_shared(self, created_by: UUID, draft: NewTea, edits: list[FieldEdit]) -> Tea:
        """共有の茶葉（owner_user_id が NULL）を作り、edits を tea_edits に残して返す。

        Raises
        ------
        TeaOwnerNotFound
            created_by の public.users の行がない。編集がなくても確かめる。
        TeaJanCodeTaken
            同じ JAN コードの共有の茶葉がもうある。
        """
        cursor = await self._connection.execute(_USER_EXISTS, (created_by,))
        if await cursor.fetchone() is None:
            raise TeaOwnerNotFound
        values = [
            list(getattr(draft, column)) if column in _ARRAY_COLUMNS else getattr(draft, column)
            for column in _DRAFT_COLUMNS
        ]
        try:
            # 失敗しても呼び出し元のトランザクションを壊さないよう、savepoint の中で入れる
            async with self._connection.transaction():
                cursor = await self._connection.execute(_INSERT, (None, *values))
        except UniqueViolation as error:
            if error.diag.constraint_name == "teas_shared_jan_code_key":
                raise TeaJanCodeTaken from error
            raise
        row = await cursor.fetchone()
        if row is None:  # pragma: no cover - insert ... returning は必ず1行返す
            raise RuntimeError("teas への insert が行を返さなかった")
        tea = _to_tea(row)
        for edit in edits:
            try:
                await self._connection.execute(
                    _INSERT_EDIT,
                    (tea.id, created_by, edit.field_name, edit.old_value, edit.new_value),
                )
            except ForeignKeyViolation as error:  # pragma: no cover - 上で行を確かめている
                raise TeaOwnerNotFound from error
        return tea
