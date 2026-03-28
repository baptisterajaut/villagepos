"""Product and order API blueprint for VillagePOS."""
import json
import queue
from flask import Blueprint, request, jsonify, Response, current_app
from models import db, Product, Order, OrderItem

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


@api.route("/stream")
def stream():
    """SSE endpoint — clients subscribe here for real-time order events."""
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


def serialize_order(o):
    """Return a JSON-serializable dict for an Order."""
    return {
        "uuid": o.uuid,
        "status": o.status,
        "created_at": o.created_at.isoformat(),
        "items": [
            {
                "product_id": item.product_id,
                "product_name": item.product.name,
                "quantity": item.quantity,
            }
            for item in o.items
        ],
    }


@api.route("/orders", methods=["POST"])
def create_order():
    """Create a new order with one or more items."""
    data = request.get_json()
    items_data = data.get("items", [])
    if not items_data:
        return jsonify({"error": "No items"}), 400

    order = Order()
    for item in items_data:
        order.items.append(OrderItem(
            product_id=item["product_id"],
            quantity=item["quantity"],
        ))
    db.session.add(order)
    db.session.commit()

    mode = current_app.config["APP_MODE"]
    order_data = serialize_order(order)

    if mode == "printer":
        from printer import print_ticket  # pylint: disable=import-outside-toplevel
        print_ticket(order.uuid, order_data["items"])

    from app import broadcast  # pylint: disable=import-outside-toplevel
    broadcast("new_order", json.dumps({"uuid": order.uuid}))

    return jsonify(order_data), 201


@api.route("/orders/<order_uuid>", methods=["GET"])
def get_order(order_uuid):
    """Return a single order by UUID."""
    order = Order.query.filter_by(uuid=order_uuid).first()
    if not order:
        return jsonify({"error": "Not found"}), 404
    return jsonify(serialize_order(order))


@api.route("/orders", methods=["GET"])
def list_orders():
    """Return the 50 most recent orders."""
    orders = Order.query.order_by(Order.created_at.desc()).limit(50).all()
    return jsonify([serialize_order(o) for o in orders])


@api.route("/orders/<order_uuid>/serve", methods=["PUT"])
def serve_order(order_uuid):
    """Mark an order as served and decrement stock for non-unlimited products."""
    order = Order.query.filter_by(uuid=order_uuid).first()
    if not order:
        return jsonify({"error": "Not found"}), 404
    if order.status == "served":
        return jsonify({"error": "Already served"}), 409

    order.status = "served"
    for item in order.items:
        product = db.session.get(Product, item.product_id)
        if product and not product.unlimited:
            product.stock -= item.quantity
    db.session.commit()

    from app import broadcast  # pylint: disable=import-outside-toplevel
    broadcast("order_served", json.dumps({"uuid": order.uuid}))
    broadcast("stock_update", json.dumps({}))

    return jsonify(serialize_order(order))
