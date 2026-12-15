"""新しく試す紅茶の候補選びのテスト。"""

from uuid import UUID

from hypothesis import given
from hypothesis import strategies as st

from server.modules.recommendation.domain import select_new_tea_candidates


def test_new_tea_candidates_exclude_owned_tea():
    owned_tea = UUID(int=1)
    unowned_tea = UUID(int=2)

    result = select_new_tea_candidates(
        candidate_tea_ids=[owned_tea, unowned_tea],
        owned_tea_ids={owned_tea},
    )

    assert list(result) == [unowned_tea]


@given(
    candidate_tea_ids=st.lists(st.uuids(), unique=True),
    data=st.data(),
)
def test_new_tea_candidates_keep_exactly_the_unowned_ids(
    candidate_tea_ids: list[UUID], data: st.DataObject
):
    owned_tea_ids = {tea_id for tea_id in candidate_tea_ids if data.draw(st.booleans())}

    result = select_new_tea_candidates(
        candidate_tea_ids=candidate_tea_ids,
        owned_tea_ids=owned_tea_ids,
    )

    assert set(result) == set(candidate_tea_ids) - owned_tea_ids
