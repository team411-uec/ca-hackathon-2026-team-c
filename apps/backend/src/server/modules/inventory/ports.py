"""inventory モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from server.modules.inventory.domain.registration_analysis import SimilarTeaCandidate


class SavePhoto(Protocol):
    """写真を保存し、署名付き URL を返す。"""

    async def __call__(self, photo: bytes, *, user_id: str) -> str: ...


class FindSimilarTeas(Protocol):
    """写真に似た茶葉を指定件数まで返す。"""

    async def __call__(self, photo: bytes, *, limit: int) -> Sequence[SimilarTeaCandidate]: ...


@dataclass(frozen=True)
class InventoryAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """
