"""catalog モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from server.modules.catalog.domain.similar_tea import SimilarTea
from server.modules.catalog.domain.tea import FieldEdit, NewTea, Tea
from server.shared.db import Connection


class ImageEmbeddingError(Exception):
    """画像の埋め込みが技術的な理由（モデル未読み込み・推論失敗・タイムアウトなど）で失敗したときに送出する。"""


class ImageEmbedder(Protocol):
    """写真を類似検索用のベクトルに変換してほしい。"""

    async def embed(self, photo: bytes) -> list[float]:
        """失敗したら ImageEmbeddingError を送出する。"""
        ...


class SimilarTeaFinder(Protocol):
    """ベクトルに近い茶葉を類似度順で返してほしい。"""

    async def find_similar(self, embedding: list[float], *, limit: int) -> list[SimilarTea]: ...


class TeaInfoCompleter(Protocol):
    """新規茶葉の空欄を推定してほしい。"""

    async def complete(
        self, known_fields: dict[str, Any], blank_field_names: list[str]
    ) -> dict[str, Any]:
        """blank_field_names の中で埋められた項目だけを返す。"""
        ...


class TeaRepository(Protocol):
    """茶葉（teas）を探す・読む・手入力で作ってほしい。"""

    async def search_visible(self, viewer_id: UUID, query: str | None) -> list[Tea]:
        """閲覧者に見える茶葉のうち、名前・メーカー・タグに query が部分一致するものを名前順で返す。

        query が None なら絞り込まない。
        """
        ...

    async def get(self, tea_id: UUID) -> Tea | None:
        """ID で茶葉を返す。なければ None。見える範囲は判定しない。"""
        ...

    async def create_private(self, owner_user_id: UUID, draft: NewTea) -> Tea:
        """owner_user_id 専用の茶葉を作って返す。"""
        ...


class SharedTeaWriter(Protocol):
    """カメラ登録の確定で、共有の茶葉と下書きから直した編集を書いてほしい。"""

    async def create_shared(self, created_by: UUID, draft: NewTea, edits: list[FieldEdit]) -> Tea:
        """共有の茶葉を作り、edits を created_by の編集として tea_edits に残して返す。

        created_by の public.users の行がなければ TeaOwnerNotFound を送出する。
        """
        ...


@dataclass(frozen=True)
class CatalogAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """

    teas: Callable[[Connection], TeaRepository]
