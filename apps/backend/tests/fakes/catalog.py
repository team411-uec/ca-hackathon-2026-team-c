"""catalog モジュールのテスト用 repository（ports.py の TeaRepository の偽物）。

まだ実装のないドメインの型は、モジュールの読み込み時には import しない。
読み込み時に import すると、このファイルを使うテストファイル全体が収集エラーになり、
ほかのテストまで動かなくなるため。
型注釈は TYPE_CHECKING の下で読み、実行時の import は関数の中で行う。
"""

import dataclasses
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

if TYPE_CHECKING:
    from server.modules.catalog.domain.tea import NewTea, Tea


def make_tea(
    *,
    name: str,
    owner_user_id: UUID | None,
    form: str = "teabag",
    maker: str | None = None,
    tags: tuple[str, ...] = (),
    tea_id: UUID | None = None,
):
    """テスト用の茶葉（ドメインの Tea）を作る。指定しない任意項目は空にする。"""
    from server.modules.catalog.domain.tea import Tea

    return Tea(
        id=tea_id or uuid4(),
        owner_user_id=owner_user_id,
        name=name,
        form=form,
        maker=maker,
        tags=tags,
    )


class FakeTeaRepository:
    """DB を使わず、茶葉をメモリ上に持つ偽 repository。

    検索の一致の仕方（名前・メーカー・タグの部分一致、大文字小文字を区別しない）と、
    見える範囲（共有の茶葉と、閲覧者本人の専用茶葉）は、実装と独立にここで再現する。
    """

    def __init__(self, teas: list[Tea] | None = None) -> None:
        self.teas: dict[UUID, Tea] = {tea.id: tea for tea in teas or []}
        self.search_calls: list[tuple[UUID, str | None]] = []
        self.created: list[tuple[UUID, NewTea]] = []

    def add(self, tea: Tea) -> None:
        """テストの準備として、茶葉を1件置く。"""
        self.teas[tea.id] = tea

    async def search_visible(self, viewer_id: UUID, query: str | None):
        """閲覧者に見える茶葉のうち、query に一致するものを名前順で返す。query が None なら全件。"""
        self.search_calls.append((viewer_id, query))
        visible = [
            tea
            for tea in self.teas.values()
            if tea.owner_user_id is None or tea.owner_user_id == viewer_id
        ]
        if query is not None:
            needle = query.casefold()
            visible = [
                tea
                for tea in visible
                if needle in tea.name.casefold()
                or (tea.maker is not None and needle in tea.maker.casefold())
                or any(needle in tag.casefold() for tag in tea.tags)
            ]
        return sorted(visible, key=lambda tea: tea.name)

    async def get(self, tea_id: UUID):
        """ID で茶葉を返す。見える範囲の判定はしない（ユースケースの責務）。"""
        return self.teas.get(tea_id)

    async def create_private(self, owner_user_id: UUID, draft: NewTea):
        """draft の値をそのまま持つ、owner_user_id 専用の茶葉を作って返す。"""
        from server.modules.catalog.domain.tea import Tea

        self.created.append((owner_user_id, draft))
        tea = Tea(id=uuid4(), owner_user_id=owner_user_id, **dataclasses.asdict(draft))
        self.teas[tea.id] = tea
        return tea


class FakeRatingRepository:
    """DB を使わず、星評価をメモリ上に持つ偽 repository（ports.py の RatingRepository の偽物）。"""

    def __init__(self) -> None:
        self.ratings: dict[tuple[UUID, UUID], object] = {}
        self.upsert_calls: list[tuple[UUID, UUID, int, str | None]] = []

    async def upsert(self, user_id: UUID, tea_id: UUID, *, stars: int, memo: str | None):
        from datetime import UTC, datetime

        from server.modules.catalog.domain.rating import Rating

        self.upsert_calls.append((user_id, tea_id, stars, memo))
        rating = Rating(
            user_id=user_id, tea_id=tea_id, stars=stars, memo=memo, updated_at=datetime.now(UTC)
        )
        self.ratings[(user_id, tea_id)] = rating
        return rating


class OwnerMissingRatingRepository(FakeRatingRepository):
    """所有者の public.users の行がまだない（GET /v1/me を呼ぶ前の）状態を再現する repository。

    DB では ratings.user_id の外部キー違反になる場面で、
    実装の repository がドメインの例外 TeaOwnerNotFound に変えて送出することを前提にする。
    """

    async def upsert(self, user_id: UUID, tea_id: UUID, *, stars: int, memo: str | None):
        from server.modules.catalog.domain.tea import TeaOwnerNotFound

        self.upsert_calls.append((user_id, tea_id, stars, memo))
        raise TeaOwnerNotFound


class LeakyTeaRepository(FakeTeaRepository):
    """見える範囲を絞らずに全件を返す、壊れた repository。

    repository が誤って他人の専用茶葉を返しても、ユースケースが取り除くことを確かめるのに使う。
    """

    async def search_visible(self, viewer_id: UUID, query: str | None):
        """閲覧者に関係なく、持っている茶葉を全件返す。"""
        self.search_calls.append((viewer_id, query))
        return sorted(self.teas.values(), key=lambda tea: tea.name)


class OwnerMissingTeaRepository(FakeTeaRepository):
    """所有者の public.users の行がまだない（GET /v1/me を呼ぶ前の）状態を再現する repository。

    DB では teas.owner_user_id の外部キー違反になる場面で、
    実装の repository がドメインの例外 TeaOwnerNotFound に変えて送出することを前提にする。
    """

    async def create_private(self, owner_user_id: UUID, draft: NewTea):
        """茶葉を作らずに TeaOwnerNotFound を送出する。"""
        from server.modules.catalog.domain.tea import TeaOwnerNotFound

        self.created.append((owner_user_id, draft))
        raise TeaOwnerNotFound
