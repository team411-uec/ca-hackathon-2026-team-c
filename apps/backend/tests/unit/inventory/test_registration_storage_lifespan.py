"""FastAPI の起動中に写真保存の依存先を利用できることを確認する。"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import SecretStr

from server import main
from server.main import create_app

SUPABASE_URL = "https://storage.example.test"
SERVICE_ROLE_KEY = "test-service-role-key"


async def test_lifespan_exposes_photo_saver_until_shutdown(monkeypatch):
    # 設定した Storage の写真保存関数を起動中に使い、終了時に解放する。
    save_photo = AsyncMock()
    events = []

    @asynccontextmanager
    async def open_saver(**_settings) -> AsyncGenerator[AsyncMock]:
        events.append("opened")
        try:
            yield save_photo
        finally:
            events.append("closed")

    open_photo_saver = Mock(side_effect=open_saver)
    monkeypatch.setattr(main, "open_registration_photo_saver", open_photo_saver)
    monkeypatch.setenv("SUPABASE_URL", SUPABASE_URL)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", SERVICE_ROLE_KEY)
    app = create_app()

    async with app.router.lifespan_context(app):
        assert app.state.registration_save_photo is save_photo
        assert events == ["opened"]

    assert getattr(app.state, "registration_save_photo", None) is None
    assert events == ["opened", "closed"]
    open_photo_saver.assert_called_once_with(
        supabase_url=SUPABASE_URL,
        service_role_key=SecretStr(SERVICE_ROLE_KEY),
        expires_in_seconds=300,
    )


@pytest.mark.parametrize("missing_setting", ["SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"])
async def test_lifespan_does_not_open_photo_saver_without_complete_settings(
    monkeypatch, missing_setting
):
    # 接続先またはキーが空なら、写真保存のクライアントを開かず起動できる。
    open_photo_saver = Mock()
    monkeypatch.setattr(main, "open_registration_photo_saver", open_photo_saver)
    monkeypatch.setenv("SUPABASE_URL", SUPABASE_URL)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", SERVICE_ROLE_KEY)
    monkeypatch.setenv(missing_setting, "")
    app = create_app()

    async with app.router.lifespan_context(app):
        assert getattr(app.state, "registration_save_photo", None) is None

    open_photo_saver.assert_not_called()
