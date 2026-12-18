"""写真と任意の JAN コードから登録候補を調べる。"""

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class SimilarTeaCandidate(Protocol):
    @property
    def tea_id(self) -> str: ...

    @property
    def score(self) -> float: ...


class SavePhoto(Protocol):
    async def __call__(self, photo: bytes, *, user_id: str) -> str: ...


class FindSimilarTeas(Protocol):
    async def __call__(self, photo: bytes, *, limit: int) -> Sequence[SimilarTeaCandidate]: ...


@dataclass(frozen=True)
class RegistrationAnalysis:
    """撮影画像の参照先と、茶葉の一致または新規登録の候補。"""

    photo_url: str
    matched_tea_id: str | None = None
    similar_teas: Sequence[SimilarTeaCandidate] = ()
    draft: Mapping[str, object] | None = None


async def analyze_registration(
    *,
    user_id: str,
    photo: bytes,
    save_photo: SavePhoto,
    find_tea_by_jan: Callable[[str], Awaitable[str | None]],
    find_similar_teas: FindSimilarTeas,
    lookup_product: Callable[[str], Awaitable[Mapping[str, object] | None]],
    allow_photo_read: Callable[[str], Awaitable[bool]],
    read_photo: Callable[[bytes], Awaitable[Mapping[str, object] | None]],
    jan_code: str | None = None,
) -> RegistrationAnalysis:
    """写真を保存し、既存茶葉の一致または新規登録用の下書きを返す。

    Parameters
    ----------
    user_id : str
        写真を登録する利用者の ID。
    photo : bytes
        撮影した画像データ。
    save_photo : SavePhoto
        画像を保存して署名付き URL を返す処理。
    find_tea_by_jan : Callable
        指定された JAN に一致する茶葉の ID を探す処理。
    find_similar_teas : FindSimilarTeas
        撮影画像に似た茶葉を探す処理。
    lookup_product : Callable
        JAN から新規登録の下書きに使える商品情報を取得する処理。
    allow_photo_read : Callable
        利用者が写真の読み取りを実行できるか判定する処理。
    read_photo : Callable
        画像を読み取り、検証済みの下書き項目を返す処理。
    jan_code : str or None
        撮影時に読み取った JAN コード。

    Returns
    -------
    RegistrationAnalysis
        署名付き URL と、一致した茶葉または類似候補付きの下書き。
    """
    photo_url = await save_photo(photo, user_id=user_id)
    similar_teas: Sequence[SimilarTeaCandidate] = ()
    draft: dict[str, object] = {}

    if jan_code is None:
        similar_teas = await find_similar_teas(photo, limit=5)
    else:
        matched_tea_id = await find_tea_by_jan(jan_code)
        if matched_tea_id is not None:
            return RegistrationAnalysis(photo_url=photo_url, matched_tea_id=matched_tea_id)
        draft.update(await lookup_product(jan_code) or {})
        draft["jan_code"] = jan_code

    required_fields = ["name", "maker", "form"]
    if draft.get("form") == "leaf":
        required_fields.append("net_weight_g")
    elif draft.get("form") == "teabag":
        required_fields.append("pieces_per_package")

    needs_photo_read = any(draft.get(field) in (None, "") for field in required_fields)
    if needs_photo_read and await allow_photo_read(user_id):
        for field, value in (await read_photo(photo) or {}).items():
            if draft.get(field) in (None, "") and value not in (None, ""):
                draft[field] = value

    return RegistrationAnalysis(photo_url=photo_url, similar_teas=tuple(similar_teas), draft=draft)
