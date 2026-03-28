"""Product CRUD and SSE stream endpoints."""
import queue
from flask import Blueprint, request, jsonify, Response
from models import db, Product

products_bp = Blueprint("products", __name__, url_prefix="/api")


def serialize_product(p):
    """Return a JSON-serializable dict for a Product."""
    return {
        "id": p.id,
        "name": p.name,
        "sale_price": p.sale_price,
        "cost_price": p.cost_price,
        "stock": p.stock,
        "unlimited": p.unlimited,
    }


@products_bp.route("/stream")
def stream():
    """SSE endpoint — clients subscribe here for real-time events."""
    from app import sse_listeners  # pylint: disable=import-outside-toplevel
    q = queue.Queue(maxsize=50)
    sse_listeners.append(q)

    def generate():
        try:
            while True:
                try:
                    event, data = q.get(timeout=30)
                    yield f"event: {event}\ndata: {data}\n\n"
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            sse_listeners.remove(q)

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@products_bp.route("/products", methods=["GET"])
def list_products():
    """Return all products ordered by id."""
    products = Product.query.order_by(Product.id).all()
    return jsonify([serialize_product(p) for p in products])


@products_bp.route("/products", methods=["POST"])
def create_product():
    """Create a new product."""
    data = request.get_json()
    p = Product(
        name=data["name"],
        sale_price=data.get("sale_price"),
        cost_price=data.get("cost_price"),
        stock=data.get("stock", 0),
        unlimited=data.get("unlimited", False),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(serialize_product(p)), 201


@products_bp.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    """Update an existing product by id."""
    p = db.get_or_404(Product, product_id)
    data = request.get_json()
    if "name" in data:
        p.name = data["name"]
    if "sale_price" in data:
        p.sale_price = data["sale_price"]
    if "cost_price" in data:
        p.cost_price = data["cost_price"]
    if "stock" in data:
        p.stock = data["stock"]
    if "unlimited" in data:
        p.unlimited = data["unlimited"]
    db.session.commit()
    return jsonify(serialize_product(p))


@products_bp.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    """Delete a product by id."""
    p = db.get_or_404(Product, product_id)
    db.session.delete(p)
    db.session.commit()
    return jsonify({"ok": True})
