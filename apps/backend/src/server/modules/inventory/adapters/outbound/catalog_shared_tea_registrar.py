"""inventory: 共有の茶葉を catalog の api.py に作らせる出口のアダプタ（issue #28）。"""

from uuid import UUID

from server.modules.catalog import api as catalog_api
from server.modules.inventory.domain.registration import (
    NewTeaFromDraft,
    RegistrationJanCodeTaken,
    RegistrationOwnerNotFound,
)


class CatalogSharedTeaRegistrar:
    """catalog に teas・tea_edits を書かせる。

    writer は、リクエストと同じ接続（トランザクション）で main.py が組み立てて渡す。
    """

    def __init__(self, writer: catalog_api.SharedTeaWriter) -> None:
        self._writer = writer

    async def register(self, user_id: UUID, tea: NewTeaFromDraft) -> UUID:
        """共有の茶葉を作って ID を返す。users の行がなければ RegistrationOwnerNotFound、

        JAN が登録済みの共有の茶葉と同じなら RegistrationJanCodeTaken。"""
        try:
            return await catalog_api.register_shared_tea(
                user_id, tea.fields, tea.ai_draft, teas=self._writer
            )
        except catalog_api.TeaOwnerNotFound as error:
            raise RegistrationOwnerNotFound from error
        except catalog_api.TeaJanCodeTaken as error:
            raise RegistrationJanCodeTaken from error
