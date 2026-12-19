"""写真登録の解析結果を表す型。"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class SimilarTeaCandidate(Protocol):
    """類似検索の候補を参照するために必要な項目。"""

    @property
    def tea_id(self) -> str: ...

    @property
    def score(self) -> float: ...


@dataclass(frozen=True)
class RegistrationAnalysis:
    """撮影画像の参照先と、茶葉の一致または新規登録の候補。"""

    photo_url: str
    matched_tea_id: str | None = None
    similar_teas: Sequence[SimilarTeaCandidate] = ()
    draft: Mapping[str, object] | None = None
    ai_disabled: bool = False
