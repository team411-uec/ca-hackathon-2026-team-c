"""catalog: 写真登録の確定向け茶葉作成・修正履歴（issue #73）。"""

import uuid
from typing import Any, LiteralString, cast

from server.modules.catalog.application.complete_new_tea_fields import (
    complete_new_tea_fields,
)
from server.modules.catalog.domain.new_tea_fields import ALLOWED_NEW_TEA_FIELDS
from server.modules.catalog.ports import TeaInfoCompleter
from server.shared.db import Connection


def _stringify(value: object) -> str | None:
    return None if value is None else str(value)


async def create_tea_from_registration(
    connection: Connection,
    *,
    user_id: uuid.UUID,
    draft_fields: dict[str, Any],
    confirmed_fields: dict[str, Any],
    completer: TeaInfoCompleter,
) -> uuid.UUID:
    """新しい茶葉を作り、確認画面での修正を tea_edits に履歴として残す。

    draft_fields（登録解析で示した下書き）と confirmed_fields（確認画面で
    ユーザーが確定した値）が異なる項目を、ユーザーによる編集として記録する。
    confirmed_fields・draft_fields のどちらにも無い空欄は、completer（#27）で補う。
    呼び出し元から渡された connection のトランザクションの中で実行するので、
    呼び出し元がロールバックすれば、ここでの書き込みもすべて取り消される。
    """
    tea_id = uuid.uuid4()
    columns = [name for name in ALLOWED_NEW_TEA_FIELDS if name in confirmed_fields]
    column_list = ", ".join(columns)
    placeholders = ", ".join(f"%({name})s" for name in columns)
    # column_list・placeholders は ALLOWED_NEW_TEA_FIELDS（固定の列名の一覧）だけから
    # 組み立てているので安全だが、list を経由すると ty が LiteralString と見なせなくなる
    insert_query = cast(
        "LiteralString", f"insert into teas (id, {column_list}) values (%(id)s, {placeholders})"
    )
    await connection.execute(insert_query, {**confirmed_fields, "id": tea_id})

    for name in columns:
        new_value = confirmed_fields[name]
        old_value = draft_fields.get(name)
        if old_value == new_value:
            continue
        await connection.execute(
            "insert into tea_edits (tea_id, user_id, field_name, old_value, new_value)"
            " values (%(tea_id)s, %(user_id)s, %(field_name)s, %(old_value)s, %(new_value)s)",
            {
                "tea_id": tea_id,
                "user_id": user_id,
                "field_name": name,
                "old_value": _stringify(old_value),
                "new_value": _stringify(new_value),
            },
        )

    await complete_new_tea_fields(tea_id, connection, completer)
    return tea_id
