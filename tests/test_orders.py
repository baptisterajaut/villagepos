"""Order API tests for VillagePOS."""


def test_create_order(seeded_client):
    """POST /orders returns 201 with uuid, status and items."""
    resp = seeded_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 2}, {"product_id": 4, "quantity": 1}]
    })
    assert resp.status_code == 201
    data = resp.get_json()
    assert "uuid" in data
    assert data["status"] == "pending"
    assert len(data["items"]) == 2


def test_get_order(seeded_client):
    """GET /orders/<uuid> returns the order with product name and quantity."""
    resp = seeded_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 3}]
    })
    uuid = resp.get_json()["uuid"]
    resp = seeded_client.get(f"/api/orders/{uuid}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["uuid"] == uuid
    assert data["items"][0]["product_name"] == "Biere"
    assert data["items"][0]["quantity"] == 3


def test_get_order_not_found(seeded_client):
    """GET /orders/<uuid> returns 404 for unknown uuid."""
    resp = seeded_client.get("/api/orders/nonexistent")
    assert resp.status_code == 404


def test_list_orders(seeded_client):
    """GET /orders returns all created orders."""
    seeded_client.post("/api/orders", json={"items": [{"product_id": 1, "quantity": 1}]})
    seeded_client.post("/api/orders", json={"items": [{"product_id": 2, "quantity": 1}]})
    resp = seeded_client.get("/api/orders")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) == 2


def test_create_order_no_items(seeded_client):
    """POST /orders with empty items list returns 400."""
    resp = seeded_client.post("/api/orders", json={"items": []})
    assert resp.status_code == 400


def test_serve_order(seeded_client):
    """PUT /orders/<uuid>/serve returns 200 and decrements stock."""
    resp = seeded_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 2}]
    })
    uuid = resp.get_json()["uuid"]
    resp = seeded_client.put(f"/api/orders/{uuid}/serve")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "served"
    # Stock decremented
    resp = seeded_client.get("/api/products")
    biere = [p for p in resp.get_json() if p["name"] == "Biere"][0]
    assert biere["stock"] == 98  # was 100, served 2


def test_serve_unlimited_no_decrement(seeded_client):
    """Serving an unlimited product does not change its stock."""
    resp = seeded_client.post("/api/orders", json={
        "items": [{"product_id": 4, "quantity": 5}]
    })
    uuid = resp.get_json()["uuid"]
    seeded_client.put(f"/api/orders/{uuid}/serve")
    resp = seeded_client.get("/api/products")
    soft = [p for p in resp.get_json() if p["name"] == "Soft"][0]
    assert soft["stock"] == 0  # unchanged


def test_serve_already_served(seeded_client):
    """PUT /orders/<uuid>/serve on an already-served order returns 409."""
    resp = seeded_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 1}]
    })
    uuid = resp.get_json()["uuid"]
    seeded_client.put(f"/api/orders/{uuid}/serve")
    resp = seeded_client.put(f"/api/orders/{uuid}/serve")
    assert resp.status_code == 409
    assert "already served" in resp.get_json()["error"].lower()


def test_serve_allows_negative_stock(seeded_client):
    """Overbooking is allowed — stock can go negative."""
    resp = seeded_client.post("/api/orders", json={
        "items": [{"product_id": 2, "quantity": 999}]
    })
    uuid = resp.get_json()["uuid"]
    resp = seeded_client.put(f"/api/orders/{uuid}/serve")
    assert resp.status_code == 200
    resp = seeded_client.get("/api/products")
    vin = [p for p in resp.get_json() if p["name"] == "Vin"][0]
    assert vin["stock"] == 50 - 999  # negative
