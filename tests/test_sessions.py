"""Tests for session management API."""


def test_open_session(client):
    """Opening a session returns it with status open."""
    resp = client.post("/api/sessions")
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["status"] == "open"
    assert data["id"] == 1


def test_open_session_fails_if_one_open(client):
    """Cannot open a second session while one is open."""
    client.post("/api/sessions")
    resp = client.post("/api/sessions")
    assert resp.status_code == 409


def test_get_current_session(client):
    """Get the current open session."""
    client.post("/api/sessions")
    resp = client.get("/api/sessions/current")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "open"


def test_get_current_session_none(client):
    """404 when no session is open."""
    resp = client.get("/api/sessions/current")
    assert resp.status_code == 404


def test_close_session(client):
    """Close an open session."""
    client.post("/api/sessions")
    resp = client.put("/api/sessions/1/close")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "closed"
    assert resp.get_json()["closed_at"] is not None


def test_reopen_session(client):
    """Reopen the last closed session."""
    client.post("/api/sessions")
    client.put("/api/sessions/1/close")
    resp = client.put("/api/sessions/1/reopen")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "open"
    assert resp.get_json()["closed_at"] is None


def test_reopen_fails_if_newer_exists(client):
    """Cannot reopen if a newer session has been created."""
    client.post("/api/sessions")
    client.put("/api/sessions/1/close")
    client.post("/api/sessions")
    client.put("/api/sessions/2/close")
    resp = client.put("/api/sessions/1/reopen")
    assert resp.status_code == 409


def test_list_sessions(client):
    """List all sessions."""
    client.post("/api/sessions")
    client.put("/api/sessions/1/close")
    client.post("/api/sessions")
    resp = client.get("/api/sessions")
    assert resp.status_code == 200
    assert len(resp.get_json()) == 2


def test_bar_log_scan_and_confirm(session_client):
    """POST bar-log entries for scan and confirm actions."""
    resp = session_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 1}]
    })
    uuid = resp.get_json()["uuid"]
    resp = session_client.post("/api/bar-log", json={
        "order_uuid": uuid, "action": "scanned"
    })
    assert resp.status_code == 201
    resp = session_client.post("/api/bar-log", json={
        "order_uuid": uuid, "action": "confirmed"
    })
    assert resp.status_code == 201
    resp = session_client.get("/api/sessions/1/bar-log")
    logs = resp.get_json()
    assert len(logs) == 2
    assert logs[0]["action"] == "scanned"
    assert logs[1]["action"] == "confirmed"


def test_session_summary(session_client):
    """Session summary computes totals correctly."""
    session_client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 2}, {"product_id": 3, "quantity": 1}]
    })
    session_client.post("/api/orders", json={
        "items": [{"product_id": 2, "quantity": 1}]
    })
    # Serve all items of first order
    resp = session_client.get("/api/orders")
    orders = resp.get_json()
    first_order = orders[0]
    for item in first_order["items"]:
        for _ in range(item["quantity"]):
            session_client.put(
                f"/api/orders/{first_order['uuid']}/serve-item",
                json={"order_item_id": item["id"]}
            )

    resp = session_client.get("/api/sessions/1/summary")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["total_orders"] == 2
    assert data["fully_served"] == 1
    assert data["revenue"] > 0
    assert data["cost"] > 0
    assert data["profit"] == data["revenue"] - data["cost"]
