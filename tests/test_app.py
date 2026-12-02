from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "orders.sqlite3")) as api:
        yield api


def test_home_and_catalog(client):
    page = client.get("/")
    assert page.status_code == 200
    assert 'lang="es"' in page.text
    assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
    assert client.get("/static/popup.js").status_code == 200
    response = client.get("/api/wines")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    wines = response.json()
    assert len(wines) == 3
    for wine in wines:
        assert client.get(f"/static/{wine['image']}").status_code == 200
    assert client.get("/static/app.py").status_code == 404


def test_order_survives_restart_and_replays_without_duplication(tmp_path):
    database = tmp_path / "orders.sqlite3"
    payload = {"request_id": str(uuid4()), "wine_id": 1, "quantity": 2}
    with TestClient(create_app(database)) as first:
        price = first.get("/api/wines").json()[0]["price_cents"]
        created = first.post("/api/orders", json=payload)
        assert created.status_code == 201
        assert created.json() == {**payload, "total_cents": 2 * price, "currency": "USD"}
    with TestClient(create_app(database)) as restarted:
        replay = restarted.post("/api/orders", json=payload)
        assert replay.status_code == 200
        assert replay.json() == created.json()
        conflict = restarted.post("/api/orders", json={**payload, "quantity": 3})
        assert conflict.status_code == 409
        assert restarted.post("/api/orders", json=payload).json() == created.json()


@pytest.mark.parametrize(("override", "expected"), [
    ({"quantity": 0}, 422),
    ({"quantity": 13}, 422),
    ({"quantity": "2"}, 422),
    ({"quantity": True}, 422),
    ({"request_id": "invalid"}, 422),
    ({"total_cents": 1}, 422),
    ({"wine_id": 999}, 404),
])
def test_rejects_invalid_orders(client, override, expected):
    payload = {"request_id": str(uuid4()), "wine_id": 1, "quantity": 2}
    assert client.post("/api/orders", json={**payload, **override}).status_code == expected
