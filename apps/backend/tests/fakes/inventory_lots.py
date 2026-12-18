"""inventory モジュールの在庫（inventory_lots）のテスト用 repository。

まだない domain の型を、このファイルを import した時点では読み込まないようにする。
未実装の間も、このファイルを使うテストが収集エラーにならず、個別に失敗するようにするため。
"""

from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

if TYPE_CHECKING:
    from server.modules.inventory.domain.lot import Lot, NewLot


class FakeLotRepository:
    """DB を使わず、在庫と茶葉をメモリに持つ偽の LotRepository。

    ユーザーごとの在庫の持ち主と、茶葉の持ち主（None なら共有）を覚えておき、
    本物と同じく他人の在庫・他人専用の茶葉は見つからない扱いにする。
    """

    def __init__(self) -> None:
        # lot_id → (持ち主のユーザーID, 在庫)
        self.lots: dict[UUID, tuple[UUID, Lot]] = {}
        # tea_id → (持ち主のユーザーID。None なら共有, 形態, 名前)
        self.teas: dict[UUID, tuple[UUID | None, str, str]] = {}

    def put_tea(
        self, tea_id: UUID, *, form: str, name: str = "テスト紅茶", owner: UUID | None = None
    ) -> None:
        """テストの準備として茶葉を置く。"""
        self.teas[tea_id] = (owner, form, name)

    def put_lot(self, user_id: UUID, lot: Lot) -> None:
        """テストの準備として在庫を置く。"""
        self.lots[lot.id] = (user_id, lot)

    async def get(self, user_id: UUID, lot_id: UUID) -> Lot | None:
        """本人の在庫だけを返す。"""
        found = self.lots.get(lot_id)
        if found is None or found[0] != user_id:
            return None
        return found[1]

    async def list_active(self, user_id: UUID) -> list[Lot]:
        """本人の飲み切っていない在庫を返す。"""
        return [lot for owner, lot in self.lots.values() if owner == user_id and not lot.finished]

    async def add(self, user_id: UUID, new_lot: NewLot) -> Lot:
        """在庫を1件作り、ID と作成日時を付けて返す。"""
        from server.modules.inventory.domain.lot import Lot

        _owner, form, name = self.teas[new_lot.tea_id]
        lot = Lot(
            id=uuid4(),
            tea_id=new_lot.tea_id,
            tea_name=name,
            form=form,
            total_g=new_lot.total_g,
            remaining_g=new_lot.remaining_g,
            grams_per_cup=new_lot.grams_per_cup,
            total_count=new_lot.total_count,
            remaining_count=new_lot.remaining_count,
            container=new_lot.container,
            purchased_on=new_lot.purchased_on,
            opened_on=new_lot.opened_on,
            finished=False,
            created_at=datetime.now(UTC),
        )
        self.lots[lot.id] = (user_id, lot)
        return lot

    async def update(self, user_id: UUID, lot: Lot) -> Lot | None:
        """本人の在庫だけを上書きする。茶葉と作成日時は元の値を保つ。"""
        found = self.lots.get(lot.id)
        if found is None or found[0] != user_id:
            return None
        current = found[1]
        updated = replace(
            lot,
            tea_id=current.tea_id,
            tea_name=current.tea_name,
            form=current.form,
            created_at=current.created_at,
        )
        self.lots[lot.id] = (user_id, updated)
        return updated

    async def delete(self, user_id: UUID, lot_id: UUID) -> bool:
        """本人の在庫だけを消す。消したら True、他人の在庫・存在しない在庫なら False を返す。"""
        found = self.lots.get(lot_id)
        if found is None or found[0] != user_id:
            return False
        del self.lots[lot_id]
        return True

    async def get_tea_form(self, user_id: UUID, tea_id: UUID) -> str | None:
        """共有の茶葉か本人専用の茶葉なら形態を返し、それ以外は None を返す。"""
        found = self.teas.get(tea_id)
        if found is None:
            return None
        owner, form, _name = found
        if owner is not None and owner != user_id:
            return None
        return form
