from httpx import Response
from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    response: Response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_health_returns_connected(client: TestClient) -> None:
    response: Response = client.get("/api/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
