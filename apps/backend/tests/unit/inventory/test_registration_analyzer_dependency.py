"""写真登録の HTTP 依存が利用者と DB 接続を解析処理に渡すことを確認する。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from psycopg import AsyncConnection

from server.main import create_app
from server.modules.inventory.domain.registration_analysis import RegistrationAnalysis
from server.shared.db import get_db

PATH = "/v1/registrations/analyze"
PHOTO = b"photo"
USER_ID = "user-1"
JAN = "4901234567894"


@pytest.mark.parametrize("authenticated", [True, False], ids=["authenticated", "rejected"])
def test_registration_route_builds_analyzer_only_for_authenticated_user(authenticated: bool):
    # 認証成功時にだけ、その利用者と DB 接続で解析関数を組み立てる。
    from server.modules.inventory.adapters.inbound.http import get_registration_user_id

    app = create_app()
    db = Mock(spec=AsyncConnection)
    analyze = AsyncMock(
        return_value=RegistrationAnalysis(
            photo_url="https://storage.example.test/photo", matched_tea_id="tea-1"
        )
    )
    factory = Mock(return_value=analyze)
    app.state.inventory = SimpleNamespace(registration_analyzer_factory=factory)

    def identify_user() -> str:
        if not authenticated:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return USER_ID

    app.dependency_overrides[get_registration_user_id] = identify_user
    app.dependency_overrides[get_db] = lambda: db

    with TestClient(app) as client:
        response = client.post(
            PATH, files={"photo": ("photo.jpg", PHOTO, "image/jpeg")}, data={"jan_code": JAN}
        )

    if authenticated:
        assert response.status_code == 200
        assert response.json()["matched_tea_id"] == "tea-1"
        factory.assert_called_once_with(db, user_id=USER_ID)
        analyze.assert_awaited_once_with(photo=PHOTO, jan_code=JAN)
    else:
        assert response.status_code == 401
        factory.assert_not_called()
        analyze.assert_not_awaited()
