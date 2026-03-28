"""Database models for VillagePOS."""
import uuid as uuid_mod
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Setting(db.Model):  # pylint: disable=too-few-public-methods
    """Key-value store for app settings (ticket title, etc.)."""

    key = db.Column(db.String(50), primary_key=True)
    value = db.Column(db.String(200), nullable=False, default="")


class Session(db.Model):  # pylint: disable=too-few-public-methods
    """A sales session (typically one per day/event)."""

    id = db.Column(db.Integer, primary_key=True)
    status = db.Column(db.String(10), nullable=False, default="open")
    opened_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    closed_at = db.Column(db.DateTime, nullable=True)
    orders = db.relationship("Order", backref="session", lazy=True)


class Product(db.Model):  # pylint: disable=too-few-public-methods
    """A product sold at the festival."""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sale_price = db.Column(db.Integer, nullable=True)
    cost_price = db.Column(db.Integer, nullable=True)
    stock = db.Column(db.Integer, nullable=False, default=0)
    unlimited = db.Column(db.Boolean, nullable=False, default=False)


class Order(db.Model):  # pylint: disable=too-few-public-methods
    """A customer order within a session."""

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(
        db.String(36), unique=True, nullable=False, default=lambda: str(uuid_mod.uuid4())
    )
    session_id = db.Column(db.Integer, db.ForeignKey("session.id"), nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

    @property
    def is_fully_served(self):
        """True when all items have served == quantity."""
        return all(item.served >= item.quantity for item in self.items)


class OrderItem(db.Model):  # pylint: disable=too-few-public-methods
    """A line item within an order."""

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    served = db.Column(db.Integer, nullable=False, default=0)
    sale_price = db.Column(db.Integer, nullable=True)
    cost_price = db.Column(db.Integer, nullable=True)
    product = db.relationship("Product")


class BarLog(db.Model):  # pylint: disable=too-few-public-methods
    """Append-only audit log of bar actions."""

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    session_id = db.Column(db.Integer, db.ForeignKey("session.id"), nullable=True)
    order_uuid = db.Column(db.String(36), nullable=False)
    action = db.Column(db.String(20), nullable=False)
    order_item_id = db.Column(db.Integer, nullable=True)
    product_name = db.Column(db.String(100), nullable=True)
