"""Tests for product CRUD API."""


def test_list_products_empty(client):
    """Empty DB returns empty list."""
    resp = client.get("/api/products")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_list_products_seeded(seeded_client):
    """Seeded DB returns 4 products."""
    resp = seeded_client.get("/api/products")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) == 4
    assert data[0]["name"] == "Biere"
    assert data[0]["sale_price"] == 250
    assert data[0]["cost_price"] == 100


def test_create_product(client):
    """Create a product with sale/cost prices."""
    resp = client.post("/api/products", json={
        "name": "Frites", "sale_price": 350, "cost_price": 150, "stock": 200
    })
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["name"] == "Frites"
    assert data["sale_price"] == 350
    assert data["cost_price"] == 150
    assert data["stock"] == 200
    assert data["unlimited"] is False


def test_update_product(seeded_client):
    """Update product stock."""
    resp = seeded_client.put("/api/products/1", json={"stock": 999})
    assert resp.status_code == 200
    assert resp.get_json()["stock"] == 999


def test_delete_product(seeded_client):
    """Delete a product."""
    resp = seeded_client.delete("/api/products/1")
    assert resp.status_code == 200
    resp = seeded_client.get("/api/products")
    assert len(resp.get_json()) == 3
