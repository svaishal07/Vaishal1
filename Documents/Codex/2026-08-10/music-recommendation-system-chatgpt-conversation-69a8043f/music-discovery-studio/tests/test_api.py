from fastapi.testclient import TestClient
from app.main import app


def csrf_headers(client: TestClient) -> dict[str, str]:
    client.get("/api/auth/status")
    return {"X-CSRF-Token": client.cookies["md_csrf"]}

def test_discovery_endpoint_returns_explainable_songs():
    with TestClient(app) as client:
        response = client.post("/api/discover", json={
            "visitor_id": "api-test-user",
            "intent": "calm acoustic music for study",
            "mood": "calm",
            "activity": "study",
            "discovery": 70,
        }, headers=csrf_headers(client))
    assert response.status_code == 200
    assert response.json()["songs"]
    assert response.json()["songs"][0]["reason"]
    assert response.headers["cache-control"] == "no-store"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_catalog_exposes_rich_local_metadata_without_external_source():
    with TestClient(app) as client:
        response = client.get("/api/catalog")
    assert response.status_code == 200
    songs = response.json()["songs"]
    assert len(songs) >= 72
    assert {"tempo", "description", "energy", "tags"} <= songs[0].keys()
    assert "fictional" in response.json()["notice"].lower()
