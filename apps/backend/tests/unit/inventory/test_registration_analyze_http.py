"""写真登録の解析 API が multipart の入力と解析結果を受け渡すことを確認する。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from server.main import create_app
from server.modules.inventory.domain.registration_analysis import RegistrationAnalysis

PATH = "/v1/registrations/analyze"
PHOTO_URL = "https://storage.example.test/photo?token=signed"


@pytest.fixture
def registration_client():
    from server.modules.inventory.adapters.inbound.http import get_registration_analyzer

    app = create_app()
    analyze = AsyncMock()
    app.dependency_overrides[get_registration_analyzer] = lambda: analyze
    with TestClient(app) as client:
        yield client, analyze


def test_passes_photo_and_jan_to_analyzer(registration_client):
    # 写真と JAN を解析関数にそのまま渡し、一致した茶葉を返す。
    client, analyze = registration_client
    analyze.return_value = RegistrationAnalysis(photo_url=PHOTO_URL, matched_tea_id="tea-1")
    jan_code = "4901234567894"

    response = client.post(
        PATH, files={"photo": ("photo.jpg", b"photo", "image/jpeg")}, data={"jan_code": jan_code}
    )

    assert response.status_code == 200
    assert response.json()["matched_tea_id"] == "tea-1"
    assert response.json()["photo_url"] == PHOTO_URL
    analyze.assert_awaited_once_with(photo=b"photo", jan_code=jan_code)


def test_returns_similar_candidates_and_draft_as_json(registration_client):
    # 類似候補と新規登録用の下書きを同じ応答に含める。
    client, analyze = registration_client
    analyze.return_value = RegistrationAnalysis(
        photo_url=PHOTO_URL,
        similar_teas=(SimpleNamespace(tea_id="tea-2", score=0.9),),
        draft={"name": "アールグレイ"},
    )

    response = client.post(PATH, files={"photo": ("photo.jpg", b"photo", "image/jpeg")})

    assert response.status_code == 200
    assert response.json() == {
        "photo_url": PHOTO_URL,
        "matched_tea_id": None,
        "similar_teas": [{"tea_id": "tea-2", "score": 0.9}],
        "draft": {"name": "アールグレイ"},
    }
    analyze.assert_awaited_once_with(photo=b"photo", jan_code=None)


def test_rejects_missing_photo_without_invoking_analyzer(registration_client):
    # 写真がないリクエストでは解析を実行しない。
    client, analyze = registration_client

    response = client.post(PATH, files={"jan_code": (None, "4901234567894")})

    assert response.status_code == 422
    assert any(error["loc"] == ["body", "photo"] for error in response.json()["detail"])
    analyze.assert_not_awaited()
