"""Tests for per-item serve/unserve and bar logging."""


def _create_order(client, items):
    """Helper: create an order and return the response JSON."""
    resp = client.post("/api/orders", json={"items": items})
    return resp.get_json()


def test_serve_one_item(session_client):
    """Serve one unit of an item."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 3}])
    item_id = order["items"][0]["id"]
    resp = session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                              json={"order_item_id": item_id})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["items"][0]["served"] == 1
    assert data["is_fully_served"] is False


def test_serve_until_complete(session_client):
    """Serve all units makes order fully served."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 2}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    resp = session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                              json={"order_item_id": item_id})
    assert resp.status_code == 200
    assert resp.get_json()["is_fully_served"] is True


def test_serve_capped_at_quantity(session_client):
    """Cannot serve more than ordered quantity."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 1}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    resp = session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                              json={"order_item_id": item_id})
    assert resp.status_code == 409
    assert "already fully served" in resp.get_json()["error"].lower()


def test_serve_decrements_stock(session_client):
    """Each serve tap decrements stock by 1."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 3}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    resp = session_client.get("/api/products")
    biere = [p for p in resp.get_json() if p["name"] == "Biere"][0]
    assert biere["stock"] == 99


def test_serve_unlimited_no_stock_change(session_client):
    """Unlimited products don't decrement stock."""
    order = _create_order(session_client, [{"product_id": 4, "quantity": 2}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    resp = session_client.get("/api/products")
    soft = [p for p in resp.get_json() if p["name"] == "Soft"][0]
    assert soft["stock"] == 0


def test_unserve_item(session_client):
    """Undo one served unit."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 3}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    resp = session_client.put(f"/api/orders/{order['uuid']}/unserve-item",
                              json={"order_item_id": item_id})
    assert resp.status_code == 200
    assert resp.get_json()["items"][0]["served"] == 1


def test_unserve_floor_zero(session_client):
    """Cannot unserve below 0."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 3}])
    item_id = order["items"][0]["id"]
    resp = session_client.put(f"/api/orders/{order['uuid']}/unserve-item",
                              json={"order_item_id": item_id})
    assert resp.status_code == 409


def test_unserve_restores_stock(session_client):
    """Unserve re-increments stock."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 3}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    session_client.put(f"/api/orders/{order['uuid']}/unserve-item",
                       json={"order_item_id": item_id})
    resp = session_client.get("/api/products")
    biere = [p for p in resp.get_json() if p["name"] == "Biere"][0]
    assert biere["stock"] == 100


def test_serve_creates_bar_log(session_client):
    """Serve action creates a bar log entry."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 2}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    resp = session_client.get("/api/sessions/1/bar-log")
    assert resp.status_code == 200
    logs = resp.get_json()
    assert len(logs) == 1
    assert logs[0]["action"] == "served"
    assert logs[0]["product_name"] == "Biere"


def test_unserve_creates_bar_log(session_client):
    """Unserve action creates a bar log entry."""
    order = _create_order(session_client, [{"product_id": 1, "quantity": 2}])
    item_id = order["items"][0]["id"]
    session_client.put(f"/api/orders/{order['uuid']}/serve-item",
                       json={"order_item_id": item_id})
    session_client.put(f"/api/orders/{order['uuid']}/unserve-item",
                       json={"order_item_id": item_id})
    resp = session_client.get("/api/sessions/1/bar-log")
    logs = resp.get_json()
    assert len(logs) == 2
    assert logs[1]["action"] == "unserved"
