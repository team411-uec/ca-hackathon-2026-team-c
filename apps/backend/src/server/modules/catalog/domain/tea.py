"""茶葉（teas の1行）の型と、見える範囲の判定（docs/spec.md の「茶葉を探す・手入力で登録」）。"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class NewTea:
    """手入力で作る茶葉の値。ID と所有者はまだ持たない。

    名前と形態だけが必須で、ほかは空（None・空のタプル）にできる。
    """

    name: str
    form: str
    maker: str | None = None
    jan_code: str | None = None
    net_weight_g: float | None = None
    pieces_per_package: int | None = None
    flavor_type: str | None = None
    flavor_name: str | None = None
    origin_country: str | None = None
    origin_region: str | None = None
    elevation_m: int | None = None
    liquor_color: str | None = None
    mouthfeel: str | None = None
    rarity: int | None = None
    body: int | None = None
    astringency: int | None = None
    sweetness: int | None = None
    seasonal_flush: str | None = None
    has_tips: bool | None = None
    caffeine_mg: float | None = None
    brew_temp_c: int | None = None
    brew_time_sec: int | None = None
    leaf_g_per_cup: float | None = None
    recommended_styles: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    description: str | None = None


@dataclass(frozen=True)
class Tea:
    """保存済みの茶葉。owner_user_id が None なら共有、値があればその人専用。"""

    id: UUID
    owner_user_id: UUID | None
    name: str
    form: str
    maker: str | None = None
    jan_code: str | None = None
    net_weight_g: float | None = None
    pieces_per_package: int | None = None
    flavor_type: str | None = None
    flavor_name: str | None = None
    origin_country: str | None = None
    origin_region: str | None = None
    elevation_m: int | None = None
    liquor_color: str | None = None
    mouthfeel: str | None = None
    rarity: int | None = None
    body: int | None = None
    astringency: int | None = None
    sweetness: int | None = None
    seasonal_flush: str | None = None
    has_tips: bool | None = None
    caffeine_mg: float | None = None
    brew_temp_c: int | None = None
    brew_time_sec: int | None = None
    leaf_g_per_cup: float | None = None
    recommended_styles: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    description: str | None = None


class TeaNotFound(Exception):
    """茶葉が存在しないか、閲覧者に見えない（他人の専用茶葉）。両者は区別しない。"""


class TeaOwnerNotFound(Exception):
    """茶葉の所有者になるユーザーの行（public.users）がまだない。

    public.users の行は GET /v1/me が初回に作るので、それより前に茶葉を作ろうとした場合にあたる。
    """


def is_visible_to(owner_user_id: UUID | None, viewer_id: UUID) -> bool:
    """茶葉が閲覧者に見えるかを返す。

    Parameters
    ----------
    owner_user_id : UUID | None
        茶葉の所有者。None なら共有の茶葉。
    viewer_id : UUID
        見ようとしているユーザーのID。

    Returns
    -------
    bool
        共有の茶葉か、閲覧者本人の専用茶葉なら True。
    """
    return owner_user_id is None or owner_user_id == viewer_id
