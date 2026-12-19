"""写真登録で新しい茶葉を作るときに受け付けるフィールド（teas の列の一部）。"""

from server.modules.catalog.domain.completable_tea_fields import COMPLETABLE_TEA_FIELDS

CORE_TEA_FIELDS = ("name", "maker", "jan_code", "form", "net_weight_g", "pieces_per_package")

ALLOWED_NEW_TEA_FIELDS = CORE_TEA_FIELDS + COMPLETABLE_TEA_FIELDS
