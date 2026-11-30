from fastapi.testclient import TestClient

from app.main import create_app


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_persistence_after_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'persist.sqlite3'}")
    with TestClient(create_app()) as first:
        response = first.post("/api/v1/trips", json={
            "name": "Выходные", "destination": "Омск", "start_date": "2027-05-10",
        })
        assert response.status_code == 201
        created = response.json()
    with TestClient(create_app()) as second:
        assert second.get("/api/v1/trips").json() == [created]
