from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import IntegrityError

from app.database import Feedback, GuestSession, SessionLocal
from app.main import app
from app.security import digest_guest_token


def unique_email() -> str:
    return f"listener-{uuid4().hex}@example.com"


def csrf_headers(client: TestClient) -> dict[str, str]:
    client.get("/api/auth/status")
    return {"X-CSRF-Token": client.cookies["md_csrf"]}


def signup(client: TestClient, email: str | None = None) -> str:
    email = email or unique_email()
    response = client.post("/api/auth/register", json={
        "display_name": "Nova Listener",
        "email": email,
        "password": "Resonance2026",
        "password_confirmation": "Resonance2026",
    }, headers=csrf_headers(client))
    assert response.status_code == 201, response.text
    assert "httponly" in response.headers.get("set-cookie", "").lower()
    return email


def test_registration_validates_and_prevents_duplicate_email():
    with TestClient(app) as client:
        weak = client.post("/api/auth/register", json={
            "display_name": "Nova", "email": unique_email(), "password": "short", "password_confirmation": "short",
        }, headers=csrf_headers(client))
        assert weak.status_code == 422

        email = signup(client)
        assert client.get("/api/account").status_code == 200
        duplicate = client.post("/api/auth/register", json={
            "display_name": "Other", "email": email, "password": "Resonance2026", "password_confirmation": "Resonance2026",
        }, headers=csrf_headers(client))
        assert duplicate.status_code == 409


def test_login_logout_and_protected_account_route():
    email = unique_email()
    with TestClient(app) as client:
        assert client.get("/api/account").status_code == 401
        signup(client, email)
        assert client.get("/api/account").status_code == 200
        assert client.post("/api/auth/logout", headers=csrf_headers(client)).status_code == 200
        assert client.get("/api/account").status_code == 401
        login = client.post("/api/auth/login", json={"email": email, "password": "Resonance2026"}, headers=csrf_headers(client))
        assert login.status_code == 200
        assert login.json()["user"]["email"] == email
        assert client.get("/api/account").status_code == 200


def test_guest_feedback_is_isolated_between_browser_sessions():
    with TestClient(app) as first, TestClient(app) as second:
        assert first.post("/api/feedback", json={"song_id": "s1", "action": "like"}, headers=csrf_headers(first)).status_code == 200
        first_profile = first.get("/api/profile").json()
        second_profile = second.get("/api/profile").json()
        assert first_profile["liked_count"] == 1
        assert second_profile["liked_count"] == 0
        # A URL containing an old client-provided visitor id cannot disclose any profile.
        assert second.get("/api/profile/legacy-browser-id").status_code == 410


def test_feedback_persists_and_can_be_updated():
    with TestClient(app) as client:
        liked = client.post("/api/feedback", json={"song_id": "s3", "action": "like"}, headers=csrf_headers(client))
        assert liked.status_code == 200
        assert client.get("/api/profile").json()["liked_count"] == 1
        skipped = client.post("/api/feedback", json={"song_id": "s3", "action": "skip"}, headers=csrf_headers(client))
        assert skipped.json()["action"] == "skip"
        assert client.get("/api/profile").json()["liked_count"] == 0


def test_recommendation_response_is_explainable_and_records_history():
    with TestClient(app) as client:
        response = client.post("/api/discover", json={
            "intent": "calm music for reading after work",
            "mood": "calm",
            "activity": "reading",
            "language": "English",
            "discovery": 72,
            "refinements": ["less mainstream"],
            "build_path": True,
        }, headers=csrf_headers(client))
        assert response.status_code == 200
        songs = response.json()["songs"]
        assert songs and songs[0]["explanation"]["score_components"]
        assert songs[0]["path_step"] == 1
        assert client.get("/api/history").json()["songs"]


def test_history_influences_ranking_and_can_be_cleared():
    payload = {
        "intent": "calm music for a quiet evening",
        "mood": "calm",
        "discovery": 50,
        "build_path": False,
    }
    with TestClient(app) as client:
        first = client.post("/api/discover", json=payload, headers=csrf_headers(client))
        assert first.status_code == 200
        first_ids = {song["id"] for song in first.json()["songs"]}

        second = client.post("/api/discover", json=payload, headers=csrf_headers(client))
        assert second.status_code == 200
        second_songs = second.json()["songs"]
        recent_components = [song["explanation"]["score_components"]["recent_exposure"] for song in second_songs if song["id"] in first_ids]
        assert recent_components and all(value < 0 for value in recent_components)

        history = client.get("/api/history").json()
        assert history["songs"] and history["moments"]
        cleared = client.delete("/api/history", headers=csrf_headers(client))
        assert cleared.status_code == 200
        assert cleared.json()["cleared"] >= 8
        assert client.get("/api/history").json() == {"songs": [], "moments": []}


def test_excluded_artist_can_be_restored_for_current_actor():
    with TestClient(app) as client:
        added = client.post("/api/excluded-artists", json={"artist": "Aarav Mehta"}, headers=csrf_headers(client))
        assert added.status_code == 200
        assert "Aarav Mehta" in client.get("/api/profile").json()["excluded_artists"]
        removed = client.delete("/api/excluded-artists/aarav%20mehta", headers=csrf_headers(client))
        assert removed.status_code == 200
        assert removed.json()["removed"] is True
        assert "Aarav Mehta" not in client.get("/api/profile").json()["excluded_artists"]


def test_mutations_require_a_matching_csrf_token():
    with TestClient(app) as client:
        denied = client.post("/api/feedback", json={"song_id": "s1", "action": "like"})
        assert denied.status_code == 403
        assert "security token" in denied.json()["detail"]

        headers = csrf_headers(client)
        allowed = client.post("/api/feedback", json={"song_id": "s1", "action": "like"}, headers=headers)
        assert allowed.status_code == 200


def test_login_is_rate_limited_with_retry_hint():
    with TestClient(app) as client:
        headers = csrf_headers(client)
        for _ in range(12):
            response = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "not-a-real-password"}, headers=headers)
            assert response.status_code == 401
        throttled = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "not-a-real-password"}, headers=headers)
        assert throttled.status_code == 429
        assert int(throttled.headers["retry-after"]) > 0


def test_feedback_uniqueness_is_enforced_per_guest_actor():
    with TestClient(app):
        with SessionLocal() as session:
            guest = GuestSession(token_hash=digest_guest_token(f"integrity-{uuid4().hex}"))
            session.add(guest)
            session.flush()
            session.add_all([
                Feedback(guest_session_id=guest.id, song_id="s1", action="like"),
                Feedback(guest_session_id=guest.id, song_id="s1", action="skip"),
            ])
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
