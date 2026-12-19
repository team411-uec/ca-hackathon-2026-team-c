"""茶葉（teas の1行）の型と、見える範囲の判定（docs/spec.md の「茶葉を探す・手入力で登録」）。"""

import json
from collections.abc import Mapping
from dataclasses import dataclass, fields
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


class TeaJanCodeTaken(Exception):
    """共有の茶葉に、同じ JAN コードの茶葉がもうある（共有の茶葉の JAN は重複できない）。"""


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


@dataclass(frozen=True)
class FieldEdit:
    """tea_edits の1行にあたる、1項目の編集。値は文字列（空なら None）で持つ。"""

    field_name: str
    old_value: str | None
    new_value: str | None


def field_text(value: object) -> str | None:
    """茶葉の項目の値を、tea_edits に残す文字列にする。

    None は None、真偽値は true・false、配列は JSON、ほかは str() にする。
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return json.dumps(list(value), ensure_ascii=False)
    return str(value)


def _comparable(value: object) -> object:
    return list(value) if isinstance(value, tuple) else value


def draft_edits(draft: Mapping[str, object], confirmed: NewTea) -> list[FieldEdit]:
    """カメラ登録の確認画面で、下書きから直した項目を編集として取り出す。

    Parameters
    ----------
    draft : Mapping[str, object]
        analyze が返した下書き。茶葉にない項目名は無視する。
    confirmed : NewTea
        確認画面で確定した値。

    Returns
    -------
    list[FieldEdit]
        下書きと確定した値が違う項目の編集。順番は NewTea の項目の順。
        下書きに出てこない項目は含めない。
    """
    edits = []
    for tea_field in fields(NewTea):
        name = tea_field.name
        if name not in draft:
            continue
        old = _comparable(draft[name])
        new = _comparable(getattr(confirmed, name))
        if old != new:
            edits.append(FieldEdit(name, field_text(old), field_text(new)))
    return edits
