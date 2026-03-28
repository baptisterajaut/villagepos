"""Session management endpoints."""
import json
from datetime import datetime, timezone
from flask import Blueprint, jsonify
from models import db, Session, BarLog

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
