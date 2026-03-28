"""Product and order API blueprint for VillagePOS."""
from flask import Blueprint, request, jsonify
from models import db, Product

api = Blueprint("api", __name__, url_prefix="/api")


def serialize_product(p):
    """Return a JSON-serializable dict for a Product."""
    return {
        "id": p.id,
        "name": p.name,
        "price": p.price,
        "stock": p.stock,
        "unlimited": p.unlimited,
    }


@api.route("/products", methods=["GET"])
def list_products():
    """Return all products ordered by id."""
    products = Product.query.order_by(Product.id).all()
    return jsonify([serialize_product(p) for p in products])


@api.route("/products", methods=["POST"])
def create_product():
    """Create a new product."""
    data = request.get_json()
    p = Product(
        name=data["name"],
        price=data.get("price"),
        stock=data.get("stock", 0),
        unlimited=data.get("unlimited", False),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(serialize_product(p)), 201


@api.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    """Update an existing product by id."""
    p = db.get_or_404(Product, product_id)
    data = request.get_json()
    if "name" in data:
        p.name = data["name"]
    if "price" in data:
        p.price = data["price"]
    if "stock" in data:
        p.stock = data["stock"]
    if "unlimited" in data:
        p.unlimited = data["unlimited"]
    db.session.commit()
    return jsonify(serialize_product(p))


@api.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    """Delete a product by id."""
    p = db.get_or_404(Product, product_id)
    db.session.delete(p)
    db.session.commit()
    return jsonify({"ok": True})
