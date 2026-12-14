import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


@pytest.mark.usefixtures("database_url")
def test_health_db_returns_ok_when_database_is_reachable(client: TestClient) -> None:
    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.json() == {"database": "ok"}
