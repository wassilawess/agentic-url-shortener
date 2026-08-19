import os
from pathlib import Path
DB_FILE = Path("test_url_shortener.db")
if DB_FILE.exists():
    DB_FILE.unlink()
os.environ["DATABASE_URL"] = "sqlite:///./test_url_shortener.db"

from fastapi.testclient import TestClient
from app.main import create_app


def test_create_redirect_and_analytics():
    client = TestClient(create_app())
    created = client.post("/api/v1/shorten", json={"url": "https://example.com"})
    assert created.status_code == 201
    code = created.json()["code"]

    response = client.get(f"/r/{code}", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/"

    analytics = client.get(f"/api/v1/urls/{code}/analytics")
    assert analytics.status_code == 200
    assert analytics.json()["total_clicks"] == 1


def test_duplicate_alias_and_missing_code():
    client = TestClient(create_app())
    first = client.post("/api/v1/shorten", json={"url": "https://example.com/a", "custom_alias": "demo"})
    assert first.status_code == 201
    second = client.post("/api/v1/shorten", json={"url": "https://example.com/b", "custom_alias": "demo"})
    assert second.status_code == 409
    assert client.get("/r/missing").status_code == 404
