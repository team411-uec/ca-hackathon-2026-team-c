"""recommendation のドメイン：dataclass と純粋な関数。標準ライブラリだけを import する。"""

from uuid import UUID


def select_new_tea_candidates(
    candidate_tea_ids: list[UUID],
    owned_tea_ids: set[UUID],
) -> list[UUID]:
    """手持ちの茶葉を除き、残った候補を元の順序で返す。"""
    return [tea_id for tea_id in candidate_tea_ids if tea_id not in owned_tea_ids]
