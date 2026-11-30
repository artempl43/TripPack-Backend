import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path / 'test.sqlite3'}")) as client:
        yield client


@pytest.fixture
def trip(client):
    response = client.post("/api/v1/trips", json={
        "name": "Отпуск", "destination": "Казань", "description": "На поезде",
        "start_date": "2027-05-10", "end_date": "2027-05-15",
    })
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def items_url(trip):
    return f"/api/v1/trips/{trip['id']}/items"
