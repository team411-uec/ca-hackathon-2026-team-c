"""カメラ登録の確定（POST /registrations/confirm）の型（issue #28）。"""

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class NewTeaFromDraft:
    """確認画面で確定した新しい茶葉と、analyze が返した下書き。"""

    fields: Mapping[str, object]
    ai_draft: Mapping[str, object] = field(default_factory=dict)


class RegistrationOwnerNotFound(Exception):
    """登録したユーザーの public.users の行がない（GET /v1/me をまだ呼んでいない）。"""


class RegistrationJanCodeTaken(Exception):
    """新しい茶葉の JAN コードが、登録済みの共有の茶葉と同じ。"""
