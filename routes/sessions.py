"""Session management endpoints."""
import json
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from models import db, Session, Setting, BarLog, Order

sessions_bp = Blueprint("sessions", __name__, url_prefix="/api")


def serialize_session(s):
    """Return a JSON-serializable dict for a Session."""
    return {
        "id": s.id,
        "status": s.status,
        "opened_at": s.opened_at.isoformat(),
        "closed_at": s.closed_at.isoformat() if s.closed_at else None,
    }


@sessions_bp.route("/sessions", methods=["POST"])
def open_session():
    """Open a new sales session."""
    existing = Session.query.filter_by(status="open").first()
    if existing:
        return jsonify({"error": "A session is already open"}), 409

    session = Session(status="open")
    db.session.add(session)
    db.session.commit()

    from app import broadcast  # pylint: disable=import-outside-toplevel
    broadcast("session_changed", json.dumps({"id": session.id, "status": "open"}))

    return jsonify(serialize_session(session)), 201


@sessions_bp.route("/sessions/current", methods=["GET"])
def get_current_session():
    """Get the currently open session."""
    session = Session.query.filter_by(status="open").first()
    if not session:
        return jsonify({"error": "No open session"}), 404
    return jsonify(serialize_session(session))


@sessions_bp.route("/sessions/<int:session_id>/close", methods=["PUT"])
def close_session(session_id):
    """Close an open session."""
    session = db.get_or_404(Session, session_id)
    if session.status == "closed":
        return jsonify({"error": "Already closed"}), 409

    session.status = "closed"
    session.closed_at = datetime.now(timezone.utc)
    db.session.commit()

    from app import broadcast  # pylint: disable=import-outside-toplevel
    broadcast("session_changed", json.dumps({"id": session.id, "status": "closed"}))

    return jsonify(serialize_session(session))


@sessions_bp.route("/sessions/<int:session_id>/reopen", methods=["PUT"])
def reopen_session(session_id):
    """Reopen a closed session (only if it's the latest)."""
    session = db.get_or_404(Session, session_id)
    if session.status == "open":
        return jsonify({"error": "Already open"}), 409

    newer = Session.query.filter(Session.id > session_id).first()
    if newer:
        return jsonify({"error": "A newer session exists"}), 409

    session.status = "open"
    session.closed_at = None
    db.session.commit()

    from app import broadcast  # pylint: disable=import-outside-toplevel
    broadcast("session_changed", json.dumps({"id": session.id, "status": "open"}))

    return jsonify(serialize_session(session))


@sessions_bp.route("/sessions", methods=["GET"])
def list_sessions():
    """List all sessions, most recent first."""
    sessions = Session.query.order_by(Session.opened_at.desc()).all()
    return jsonify([serialize_session(s) for s in sessions])


@sessions_bp.route("/bar-log", methods=["POST"])
def create_bar_log():
    """Log a bar action (scan or confirm)."""
    data = request.get_json()
    order = Order.query.filter_by(uuid=data["order_uuid"]).first()
    session_id = order.session_id if order else None

    log = BarLog(
        session_id=session_id,
        order_uuid=data["order_uuid"],
        action=data["action"],
    )
    db.session.add(log)
    db.session.commit()
    return jsonify({"ok": True}), 201


@sessions_bp.route("/sessions/<int:session_id>/summary", methods=["GET"])
def get_session_summary(session_id):
    """Compute and return session summary."""
    db.get_or_404(Session, session_id)
    orders = Order.query.filter_by(session_id=session_id).all()

    total_orders = len(orders)
    fully_served = sum(1 for o in orders if o.is_fully_served)

    revenue = 0
    cost = 0
    cost_complete = True
    product_breakdown = {}

    for order in orders:
        for item in order.items:
            revenue += (item.sale_price or 0) * item.quantity
            if item.cost_price is not None:
                cost += item.cost_price * item.quantity
            else:
                cost_complete = False

            name = item.product.name
            if name not in product_breakdown:
                product_breakdown[name] = {"ordered": 0, "served": 0}
            product_breakdown[name]["ordered"] += item.quantity
            product_breakdown[name]["served"] += item.served

    return jsonify({
        "total_orders": total_orders,
        "fully_served": fully_served,
        "not_fully_served": total_orders - fully_served,
        "revenue": revenue,
        "cost": cost,
        "profit": revenue - cost,
        "cost_complete": cost_complete,
        "products": product_breakdown,
    })


@sessions_bp.route("/settings", methods=["GET"])
def get_settings():
    """Return all settings as a dict."""
    rows = Setting.query.all()
    return jsonify({r.key: r.value for r in rows})


@sessions_bp.route("/settings", methods=["PUT"])
def update_settings():
    """Update settings (merge). Body: {"key": "value", ...}."""
    data = request.get_json()
    for key, value in data.items():
        setting = db.session.get(Setting, key)
        if setting:
            setting.value = value
        else:
            db.session.add(Setting(key=key, value=value))
    db.session.commit()
    return jsonify({"ok": True})


@sessions_bp.route("/sessions/<int:session_id>/bar-log", methods=["GET"])
def get_bar_log(session_id):
    """List all bar log entries for a session."""
    logs = BarLog.query.filter_by(session_id=session_id)\
        .order_by(BarLog.timestamp).all()
    return jsonify([{
        "id": log.id,
        "timestamp": log.timestamp.isoformat(),
        "order_uuid": log.order_uuid,
        "action": log.action,
        "order_item_id": log.order_item_id,
        "product_name": log.product_name,
    } for log in logs])
