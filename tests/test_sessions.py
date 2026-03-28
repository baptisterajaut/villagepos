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
