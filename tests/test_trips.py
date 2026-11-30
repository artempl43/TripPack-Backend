import pytest
from sqlalchemy.exc import IntegrityError

TRIPS = "/api/v1/trips"
START = "2027-05-10"


def test_trip_crud(client, trip):
    url = f"{TRIPS}/{trip['id']}"
    assert client.get(TRIPS).json() == [trip]
    assert client.get(url).json() == trip
    changed = client.patch(url, json={"name": " Выходные ", "description": None})
    assert changed.status_code == 200
    assert changed.json() == {**trip, "name": "Выходные", "description": None}
    deleted = client.delete(url)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(url).status_code == 404
    assert client.get(TRIPS).json() == []


@pytest.mark.parametrize("operation", ["create", "copy"])
@pytest.mark.parametrize("dates,valid", [
    ({}, False),
    ({"end_date": START}, False),
    ({"start_date": None}, False),
    ({"start_date": "2027-02-30"}, False),
    ({"start_date": START, "end_date": 0}, False),
    ({"start_date": "1795996800"}, False),
    ({"start_date": START}, True),
    ({"start_date": START, "end_date": None}, True),
    ({"start_date": START, "end_date": START}, True),
    ({"start_date": START, "end_date": "2027-05-11"}, True),
    ({"start_date": START, "end_date": "2027-05-09"}, False),
])
def test_new_trip_dates(client, trip, operation, dates, valid):
    url = TRIPS if operation == "create" else f"{TRIPS}/{trip['id']}/copy"
    data = {"name": "Новая", **dates}
    if operation == "create":
        data["destination"] = "Омск"
    response = client.post(url, json=data)
    if valid:
        assert response.status_code == 201
        created = response.json()
        assert created["start_date"] == dates["start_date"]
        assert created["end_date"] == dates.get("end_date")
        assert client.get(f"{TRIPS}/{created['id']}").json() == created
    else:
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"][-1] in {"start_date", "end_date"}
        assert client.get(TRIPS).json() == [trip]


@pytest.mark.parametrize("changes,valid", [
    ({"start_date": None}, False),
    ({"end_date": "2027-05-15T00:00:00"}, False),
    ({"start_date": "2027-05-16"}, False),
    ({"end_date": "2027-05-09"}, False),
    ({"start_date": "2027-08-03", "end_date": "2027-08-02"}, False),
    ({"end_date": None}, True),
    ({"start_date": "2027-05-15"}, True),
    ({"end_date": START}, True),
    ({"start_date": "2027-08-03", "end_date": None}, True),
    ({"start_date": "2027-08-03", "end_date": "2027-08-04"}, True),
])
def test_partial_date_update(client, trip, changes, valid):
    url = f"{TRIPS}/{trip['id']}"
    changes = {**changes, "name": "Новые планы"}
    response = client.patch(url, json=changes)
    if valid:
        assert response.status_code == 200
        assert response.json() == {**trip, **changes}
    else:
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"][-1] in {"start_date", "end_date"}
    assert client.get(url).json() == ({**trip, **changes} if valid else trip)


def test_update_open_trip(client, trip):
    url = f"{TRIPS}/{trip['id']}"
    assert client.patch(url, json={"end_date": None}).status_code == 200
    changed = client.patch(url, json={"start_date": "2028-07-01"})
    assert changed.status_code == 200
    assert changed.json()["end_date"] is None
    assert client.patch(url, json={"end_date": "2028-06-30"}).status_code == 422
    assert client.patch(url, json={"end_date": "2028-07-01"}).status_code == 200


@pytest.mark.parametrize("field", ["name", "destination"])
@pytest.mark.parametrize("value", ["", "  ", None])
def test_trip_required_text(client, trip, field, value):
    data = {"name": "Копия", "destination": "Омск", "start_date": START, field: value}
    url = f"{TRIPS}/{trip['id']}"
    assert client.post(TRIPS, json=data).status_code == 422
    assert client.post(url + "/copy", json=data).status_code == 422
    assert client.patch(url, json={field: value}).status_code == 422
    assert client.get(TRIPS).json() == [trip]


def test_empty_copy_with_overrides(client, trip):
    data = {"name": "Новая", "start_date": START, "destination": "Омск", "description": None}
    response = client.post(f"{TRIPS}/{trip['id']}/copy", json=data)
    assert response.status_code == 201
    copied = response.json()
    assert copied == {**data, "id": copied["id"], "end_date": None}
    assert copied["id"] != trip["id"]
    assert client.get(f"{TRIPS}/{copied['id']}/items").json() == []


def test_copy_checklist_independently(client, trip, items_url):
    items = [
        {"name": "Билет", "category": "documents", "quantity": 2, "is_packed": True},
        {"name": "Куртка", "category": "clothes", "quantity": 1, "is_packed": False},
    ]
    originals = [client.post(items_url, json=item).json() for item in items]
    response = client.post(f"{TRIPS}/{trip['id']}/copy", json={"name": "Копия", "start_date": START})
    assert response.status_code == 201
    copied = response.json()
    assert copied["destination"] == trip["destination"]
    assert copied["description"] == trip["description"]
    assert copied["end_date"] is None
    assert copied["id"] != trip["id"]
    url = f"{TRIPS}/{copied['id']}"
    copied_items = client.get(url + "/items").json()
    assert len(copied_items) == len(originals)
    assert {item["id"] for item in copied_items}.isdisjoint(item["id"] for item in originals)
    for new, old in zip(copied_items, originals, strict=True):
        assert new == {**old, "id": new["id"], "trip_id": copied["id"], "is_packed": False}
    assert client.delete(url).status_code == 204
    assert client.get(items_url).json() == originals
    assert client.get(f"{TRIPS}/{trip['id']}").json() == trip


def test_missing_trip(client):
    url = f"{TRIPS}/123"
    responses = [
        client.get(url), client.patch(url, json={"name": "Новая"}), client.delete(url),
        client.post(url + "/copy", json={"name": "Копия", "start_date": START}),
        client.get(url + "/items"), client.get(url + "/progress"),
        client.post(url + "/items", json={"name": "Билет", "category": "documents"}),
    ]
    for response in responses:
        assert response.status_code == 404
        assert response.json()["detail"]


def test_copy_rolls_back_if_an_item_cannot_be_saved(client, trip, items_url):
    original = client.post(items_url, json={"name": "Паспорт", "category": "documents"}).json()
    with client.app.state.engine.begin() as connection:
        connection.exec_driver_sql("""
            CREATE TRIGGER reject_item BEFORE INSERT ON items
            BEGIN SELECT RAISE(ABORT, 'test insert failure'); END
        """)
    with pytest.raises(IntegrityError):
        client.post(f"{TRIPS}/{trip['id']}/copy", json={"name": "Копия", "start_date": START})
    assert client.get(TRIPS).json() == [trip]
    assert client.get(items_url).json() == [original]
