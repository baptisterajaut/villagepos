"""Tests for order API."""


def test_create_order_requires_session(seeded_client):
    """Cannot create order without an open session."""
    resp = seeded_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 2}]
    })
    assert resp.status_code == 409


def test_create_order(session_client):
    """Create an order with session and price snapshots."""
    resp = session_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 2}, {"product_id": 4, "quantity": 1}]
    })
    assert resp.status_code == 201
    data = resp.get_json()
    assert "uuid" in data
    assert data["session_id"] == 1
    assert len(data["items"]) == 2
    assert data["items"][0]["sale_price"] == 250
    assert data["items"][0]["cost_price"] == 100
    assert data["items"][0]["served"] == 0
    assert data["is_fully_served"] is False


def test_create_order_no_items(session_client):
    """Empty items list is rejected."""
    resp = session_client.post("/api/orders", json={"items": []})
    assert resp.status_code == 400


def test_get_order(session_client):
    """Get order by UUID includes all item details."""
    resp = session_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 3}]
    })
    uuid = resp.get_json()["uuid"]
    resp = session_client.get(f"/api/orders/{uuid}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["uuid"] == uuid
    assert data["items"][0]["product_name"] == "Biere"
    assert data["items"][0]["quantity"] == 3
    assert data["items"][0]["served"] == 0


def test_get_order_not_found(session_client):
    """404 for unknown UUID."""
    resp = session_client.get("/api/orders/nonexistent")
    assert resp.status_code == 404


def test_list_orders(session_client):
    """List returns recent orders."""
    session_client.post("/api/orders", json={"items": [{"product_id": 1, "quantity": 1}]})
    session_client.post("/api/orders", json={"items": [{"product_id": 2, "quantity": 1}]})
    resp = session_client.get("/api/orders")
    assert resp.status_code == 200
    assert len(resp.get_json()) == 2


def test_order_total(session_client):
    """Order response includes total in cents."""
    resp = session_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 2}, {"product_id": 3, "quantity": 1}]
    })
    data = resp.get_json()
    # 2 * 250 + 1 * 400 = 900 cents
    assert data["total"] == 900
