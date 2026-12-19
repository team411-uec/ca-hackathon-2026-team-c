"""写真登録 API と起動時に用意した写真保存処理の接続を確認する。"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from functools import partial
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from server import main
from server.main import configure_registration, create_app
from server.shared.db import get_db

PHOTO_URL = "https://storage.example.test/photo?token=signed"
USER_ID = "user-1"


@pytest.mark.parametrize("storage_available", [True, False], ids=["configured", "unavailable"])
def test_registration_route_uses_the_lifespan_photo_saver(monkeypatch, storage_available: bool):
    # 保存処理を起動できた場合だけ解析に進み、取得した写真 URL を返す。
    from server.main import save_registration_photo

    save_photo = AsyncMock(return_value=PHOTO_URL)

    @asynccontextmanager
    async def open_saver(**_settings) -> AsyncGenerator[AsyncMock]:
        yield save_photo

    monkeypatch.setenv("SUPABASE_URL", "https://storage.example.test")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "test-key" if storage_available else "")
    monkeypatch.setattr(main, "open_registration_photo_saver", open_saver)
    jan_search = AsyncMock(return_value="tea-1")
    monkeypatch.setattr(main, "build_registration_jan_search", Mock(return_value=jan_search))
    app = create_app()
    fake_db = Mock()
    app.dependency_overrides[get_db] = lambda: fake_db
    configure_registration(
        app,
        authenticate=AsyncMock(return_value=USER_ID),
        embedder=Mock(),
        save_photo=partial(save_registration_photo, app),
        lookup_product=AsyncMock(),
        allow_photo_read=AsyncMock(),
        read_photo=AsyncMock(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/v1/registrations/analyze",
            headers={"Authorization": "Bearer test-token"},
            files={"photo": ("photo.jpg", b"photo", "image/jpeg")},
            data={"jan_code": "4901234567894"},
        )

    if storage_available:
        assert response.status_code == 200
        assert response.json()["photo_url"] == PHOTO_URL
        save_photo.assert_awaited_once_with(b"photo", user_id=USER_ID)
        jan_search.assert_awaited_once_with("4901234567894")
    else:
        assert response.status_code == 503
        save_photo.assert_not_awaited()
        jan_search.assert_not_awaited()
