"""catalog: 新規茶葉の空欄をAIで補うユースケース（issue #27）。"""

import uuid

from server.modules.catalog.domain.completable_tea_fields import COMPLETABLE_TEA_FIELDS
from server.modules.catalog.ports import TeaInfoCompleter
from server.shared.db import Connection

_CONTEXT_FIELDS = ("name", "maker", "form", "jan_code")


async def complete_new_tea_fields(
    tea_id: uuid.UUID, connection: Connection, completer: TeaInfoCompleter
) -> None:
    """新しい茶葉の空欄だけを埋める。既存の値（None でない値）は上書きしない。

    埋めた項目は tea_field_sources に source='ai' として記録する。
    """
    columns = _CONTEXT_FIELDS + COMPLETABLE_TEA_FIELDS
    cursor = await connection.execute(
        f"select {', '.join(columns)} from teas where id = %(tea_id)s",
        {"tea_id": tea_id},
    )
    row = await cursor.fetchone()
    if row is None:
        return

    values = dict(zip(columns, row, strict=True))
    known_fields = {name: value for name, value in values.items() if value is not None}
    blank_field_names = [name for name in COMPLETABLE_TEA_FIELDS if values[name] is None]
    if not blank_field_names:
        return

    completed = await completer.complete(known_fields, blank_field_names)
    completed = {name: value for name, value in completed.items() if name in blank_field_names}
    if not completed:
        return

    set_clause = ", ".join(
        f"{name} = %({name})s" for name in COMPLETABLE_TEA_FIELDS if name in completed
    )
    await connection.execute(
        f"update teas set {set_clause} where id = %(tea_id)s",
        {**completed, "tea_id": tea_id},
    )
    for name in completed:
        await connection.execute(
            "insert into tea_field_sources (tea_id, field_name, source)"
            " values (%(tea_id)s, %(field_name)s, 'ai')",
            {"tea_id": tea_id, "field_name": name},
        )
