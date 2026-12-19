"""catalog モジュールが他のモジュールに公開する関数。

他のモジュールから import してよいのは、このファイルだけ（import-linter で検査する）。
DB に書き込む関数は、呼び出し元のトランザクションに乗れるよう、
接続（server.shared.db.Connection）を引数で受け取る。
"""

from collections.abc import Mapping
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from server.modules.catalog.application import register_shared_tea as _register
from server.modules.catalog.domain.tea import NewTea, TeaJanCodeTaken, TeaOwnerNotFound
from server.modules.catalog.ports import SharedTeaWriter
from server.shared.limits import PG_INT_MAX

__all__ = [
    "NewTeaRequest",
    "SharedTeaWriter",
    "TeaJanCodeTaken",
    "TeaOwnerNotFound",
    "register_shared_tea",
]


class NewTeaRequest(BaseModel):
    """POST /teas の本文。範囲は docs/er.md・マイグレーションの CHECK 制約に合わせる。

    所有者はサーバーが決めるので受け取らない。知らない項目は 422 にする。
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    form: Literal["teabag", "leaf"]
    maker: str | None = None
    jan_code: Annotated[str, Field(pattern=r"^([0-9]{8}|[0-9]{13})$")] | None = None
    net_weight_g: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    pieces_per_package: Annotated[int, Field(gt=0, le=PG_INT_MAX)] | None = None
    flavor_type: Literal["flavoured", "scented", "none"] | None = None
    flavor_name: str | None = None
    origin_country: str | None = None
    origin_region: str | None = None
    elevation_m: Annotated[int, Field(ge=0, le=PG_INT_MAX)] | None = None
    liquor_color: str | None = None
    mouthfeel: str | None = None
    rarity: Annotated[int, Field(ge=1, le=3)] | None = None
    body: Annotated[int, Field(ge=1, le=3)] | None = None
    astringency: Annotated[int, Field(ge=1, le=3)] | None = None
    sweetness: Annotated[int, Field(ge=1, le=3)] | None = None
    seasonal_flush: str | None = None
    has_tips: bool | None = None
    caffeine_mg: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = None
    brew_temp_c: Annotated[int, Field(ge=0, le=100)] | None = None
    brew_time_sec: Annotated[int, Field(gt=0, le=PG_INT_MAX)] | None = None
    leaf_g_per_cup: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    recommended_styles: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    description: str | None = None

    @field_validator("*")
    @classmethod
    def _reject_nul(cls, value: object) -> object:
        """文字列（配列の要素を含む）に NUL があれば拒否する。

        PostgreSQL の text には NUL を保存できず、DB で 500 になるため。
        """
        texts = value if isinstance(value, list) else [value]
        if any(isinstance(text, str) and "\x00" in text for text in texts):
            raise ValueError("text must not contain NUL characters")
        return value

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        """前後の空白（全角を含む）を取り除き、空になれば拒否する。"""
        stripped = value.strip()
        if not stripped:
            raise ValueError("name must not be blank")
        return stripped

    def to_draft(self) -> NewTea:
        """ドメインの NewTea にする。"""
        values = self.model_dump()
        values["recommended_styles"] = tuple(self.recommended_styles)
        values["tags"] = tuple(self.tags)
        return NewTea(**values)


async def register_shared_tea(
    user_id: UUID,
    fields: Mapping[str, object],
    ai_draft: Mapping[str, object],
    *,
    teas: SharedTeaWriter,
) -> UUID:
    """カメラ登録の確定で、共有の茶葉を作って ID を返す（issue #28）。

    teas は呼び出し元の接続（トランザクション）で作ったものを渡す（main.py が組み立てる）。

    Parameters
    ----------
    user_id : UUID
        登録したユーザーのID。下書きから直した項目は、このユーザーの編集として残す。
    fields : Mapping[str, object]
        確定した茶葉の値。NewTeaRequest と同じ形で検査する。
    ai_draft : Mapping[str, object]
        analyze が返した下書き。なければ空。
    teas : SharedTeaWriter
        共有の茶葉を書く repository。

    Returns
    -------
    UUID
        作った茶葉のID。

    Raises
    ------
    TeaOwnerNotFound
        user_id の public.users の行がない。
    TeaJanCodeTaken
        同じ JAN コードの共有の茶葉がもうある。
    """
    confirmed = NewTeaRequest.model_validate(dict(fields)).to_draft()
    tea = await _register.register_shared_tea(user_id, confirmed, ai_draft, teas=teas)
    return tea.id
