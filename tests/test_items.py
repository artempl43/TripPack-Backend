import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

ITEM = {"name": "Паспорт", "category": "documents"}


def test_item_crud(client, trip, items_url):
    response = client.post(items_url, json=ITEM)
    assert response.status_code == 201
    item = response.json()
    assert item == {**ITEM, "trip_id": trip["id"], "id": item["id"], "quantity": 1, "is_packed": False}
    url = f"/api/v1/items/{item['id']}"
    changes = {"name": " Билеты ", "quantity": 2, "is_packed": True}
    changed = client.patch(url, json=changes)
    assert changed.status_code == 200
    assert changed.json() == {**item, **changes, "name": "Билеты"}
    assert client.get(items_url).json() == [changed.json()]
    deleted = client.delete(url)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(items_url).json() == []
    assert client.patch(url, json={"name": "Новая"}).status_code == 404
    assert client.delete(url).status_code == 404


@pytest.mark.parametrize("changes", [
    {"name": ""}, {"name": "  "}, {"name": None},
    {"quantity": 0}, {"quantity": -1}, {"quantity": 1.5}, {"quantity": True}, {"quantity": None},
    {"category": "unknown"}, {"category": None}, {"is_packed": None},
])
def test_item_validation(client, items_url, changes):
    item = client.post(items_url, json=ITEM).json()
    assert client.post(items_url, json={**ITEM, **changes}).status_code == 422
    url = f"/api/v1/items/{item['id']}"
    assert client.patch(url, json=changes).status_code == 422
    assert client.get(items_url).json() == [item]


def test_categories_and_filters(client, items_url):
    categories = client.get("/api/v1/categories").json()
    assert {c["code"]: c["name"] for c in categories} == {
        "documents": "Документы", "clothes": "Одежда", "electronics": "Электроника",
        "hygiene": "Гигиена", "medicine": "Аптечка", "food": "Еда", "other": "Прочее",
    }
    passport = client.post(items_url, json=ITEM).json()
    ticket = client.post(items_url, json={**ITEM, "name": "Билет", "is_packed": True}).json()
    shirt = client.post(items_url, json={"name": "Майка", "category": "clothes"}).json()
    assert client.get(items_url, params={"category": "documents"}).json() == [passport, ticket]
    assert client.get(items_url, params={"is_packed": False}).json() == [passport, shirt]
    params = {"category": "documents", "is_packed": True}
    assert client.get(items_url, params=params).json() == [ticket]
    assert client.get(items_url, params={"category": "unknown"}).status_code == 422


def test_progress_recalculated(client, trip, items_url):
    url = f"/api/v1/trips/{trip['id']}/progress"

    def check(total, packed, percent):
        response = client.get(url)
        assert response.status_code == 200
        assert response.json() == {
            "total_items": total, "packed_items": packed, "unpacked_items": total - packed,
            "progress_percent": percent,
        }

    check(0, 0, 0)
    client.post(items_url, json={**ITEM, "quantity": 5, "is_packed": True})
    second = client.post(items_url, json=ITEM).json()
    third = client.post(items_url, json=ITEM).json()
    check(3, 1, 33.33)
    client.patch(f"/api/v1/items/{second['id']}", json={"is_packed": True})
    check(3, 2, 66.67)
    client.delete(f"/api/v1/items/{third['id']}")
    check(2, 2, 100)


def test_sqlite_foreign_key_and_cascade(client, trip, items_url):
    item = client.post(items_url, json=ITEM).json()
    assert client.delete(f"/api/v1/trips/{trip['id']}").status_code == 204
    assert client.patch(f"/api/v1/items/{item['id']}", json={"quantity": 2}).status_code == 404
    with client.app.state.engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        with pytest.raises(IntegrityError):
            connection.execute(text(
                "INSERT INTO items (trip_id, name, category, quantity, is_packed) "
                "VALUES (:id, 'A', 'other', 1, 0)"
            ), {"id": trip["id"]})
