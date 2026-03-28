"""Session management endpoints."""
from flask import Blueprint

sessions_bp = Blueprint("sessions", __name__, url_prefix="/api")
