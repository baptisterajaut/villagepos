"""Order management endpoints."""
import json
from flask import Blueprint, request, jsonify, current_app
from models import db, Product, Order, OrderItem, Session

orders_bp = Blueprint("orders", __name__, url_prefix="/api")


def serialize_order(o):
    """Return a JSON-serializable dict for an Order."""
    items = []
    total = 0
    for item in o.items:
        item_total = (item.sale_price or 0) * item.quantity
        total += item_total
        items.append({
            "id": item.id,
            "product_id": item.product_id,
            "product_name": item.product.name,
            "quantity": item.quantity,
            "served": item.served,
            "sale_price": item.sale_price,
            "cost_price": item.cost_price,
        })
    return {
        "uuid": o.uuid,
        "session_id": o.session_id,
        "created_at": o.created_at.isoformat(),
        "is_fully_served": o.is_fully_served,
        "total": total,
        "items": items,
    }


@orders_bp.route("/orders", methods=["POST"])
def create_order():
    """Create a new order in the current session."""
    current_session = Session.query.filter_by(status="open").first()
    if not current_session:
        return jsonify({"error": "No open session"}), 409

    data = request.get_json()
    items_data = data.get("items", [])
    if not items_data:
        return jsonify({"error": "No items"}), 400

    order = Order(session_id=current_session.id)
    for item_data in items_data:
        product = db.session.get(Product, item_data["product_id"])
        order.items.append(OrderItem(
            product_id=item_data["product_id"],
            quantity=item_data["quantity"],
            sale_price=product.sale_price if product else None,
            cost_price=product.cost_price if product else None,
        ))
    db.session.add(order)
    db.session.commit()

    order_data = serialize_order(order)

    mode = current_app.config["APP_MODE"]
    if mode == "printer":
        from printer import print_ticket  # pylint: disable=import-outside-toplevel
        print_ticket(order.uuid, order_data["items"])

    from app import broadcast  # pylint: disable=import-outside-toplevel
    broadcast("new_order", json.dumps({"uuid": order.uuid}))

    return jsonify(order_data), 201


@orders_bp.route("/orders/<order_uuid>", methods=["GET"])
def get_order(order_uuid):
    """Return a single order by UUID."""
    order = Order.query.filter_by(uuid=order_uuid).first()
    if not order:
        return jsonify({"error": "Not found"}), 404
    return jsonify(serialize_order(order))


@orders_bp.route("/orders", methods=["GET"])
def list_orders():
    """Return the 50 most recent orders."""
    orders = Order.query.order_by(Order.created_at.desc()).limit(50).all()
    return jsonify([serialize_order(o) for o in orders])
