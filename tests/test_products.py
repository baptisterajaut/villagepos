"""Tests for product CRUD API endpoints."""


def test_list_products_empty(client):
    """GET /api/products returns empty list when no products exist."""
    resp = client.get("/api/products")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_list_products_seeded(seeded_client):
    """GET /api/products returns all seeded products in id order."""
    resp = seeded_client.get("/api/products")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) == 4
    assert data[0]["name"] == "Biere"


def test_create_product(client):
    """POST /api/products creates a product and returns 201."""
    resp = client.post("/api/products", json={"name": "Frites", "stock": 200})
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["name"] == "Frites"
    assert data["stock"] == 200
    assert data["unlimited"] is False


def test_update_product(seeded_client):
    """PUT /api/products/<id> updates product fields."""
    resp = seeded_client.put("/api/products/1", json={"stock": 999})
    assert resp.status_code == 200
    assert resp.get_json()["stock"] == 999


def test_delete_product(seeded_client):
    """DELETE /api/products/<id> removes the product."""
    resp = seeded_client.delete("/api/products/1")
    assert resp.status_code == 200
    resp = seeded_client.get("/api/products")
    assert len(resp.get_json()) == 3
