"""写真登録の設定を公開済みの HTTP ルートから使えることを確認する。"""

from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient
from psycopg import AsyncConnection

from server import main
from server.main import create_app
from server.shared.db import get_db

PATH = "/v1/registrations/analyze"
USER_ID = "user-1"
JAN = "4901234567894"
PHOTO_URL = "https://storage.example.test/photo?token=signed"


@pytest.mark.parametrize("accepted", [True, False], ids=["valid-bearer", "invalid-bearer"])
def test_configures_authentication_and_analysis_for_registration(monkeypatch, accepted: bool):
    # Bearer トークンが認証された場合だけ、設定済みの写真保存と JAN 検索を使う。
    from server.main import configure_registration

    app = create_app()
    db = Mock(spec=AsyncConnection)
    app.dependency_overrides[get_db] = lambda: db
    authenticate = AsyncMock(return_value=USER_ID if accepted else None)
    save_photo = AsyncMock(return_value=PHOTO_URL)
    jan_search = AsyncMock(return_value="tea-1")
    make_jan_search = Mock(return_value=jan_search)
    monkeypatch.setattr(main, "build_registration_jan_search", make_jan_search)

    configure_registration(
        app,
        authenticate=authenticate,
        embedder=Mock(),
        save_photo=save_photo,
        lookup_product=AsyncMock(),
        allow_photo_read=AsyncMock(),
        read_photo=AsyncMock(),
    )

    with TestClient(app) as client:
        response = client.post(
            PATH,
            headers={"Authorization": "Bearer test-token"},
            files={"photo": ("photo.jpg", b"photo", "image/jpeg")},
            data={"jan_code": JAN},
        )

    authenticate.assert_awaited_once_with("test-token")
    if accepted:
        assert response.status_code == 200
        assert response.json()["matched_tea_id"] == "tea-1"
        assert response.json()["photo_url"] == PHOTO_URL
        make_jan_search.assert_called_once_with(db, user_id=USER_ID)
        jan_search.assert_awaited_once_with(JAN)
        save_photo.assert_awaited_once_with(b"photo", user_id=USER_ID)
    else:
        assert response.status_code == 401
        make_jan_search.assert_not_called()
        save_photo.assert_not_awaited()
