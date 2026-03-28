"""Pytest fixtures for VillagePOS tests."""
import pytest
from app import create_app
from models import db as _db, Product, Session


@pytest.fixture
def app():  # pylint: disable=redefined-outer-name
    """Application fixture with in-memory SQLite database."""
    flask_app = create_app()
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    flask_app.config["TESTING"] = True
    with flask_app.app_context():
        _db.drop_all()
        _db.create_all()
        yield flask_app


@pytest.fixture
def client(app):  # pylint: disable=redefined-outer-name
    """Test client fixture."""
    return app.test_client()


@pytest.fixture
def seeded_client(app):  # pylint: disable=redefined-outer-name
    """Client with seed products loaded."""
    defaults = [
        Product(name="Biere", sale_price=250, cost_price=100, stock=100, unlimited=False),
        Product(name="Vin", sale_price=300, cost_price=120, stock=50, unlimited=False),
        Product(name="Saucisse", sale_price=400, cost_price=200, stock=80, unlimited=False),
        Product(name="Soft", sale_price=150, cost_price=50, stock=0, unlimited=True),
    ]
    _db.session.add_all(defaults)
    _db.session.commit()
    return app.test_client()


@pytest.fixture
def session_client(app):  # pylint: disable=redefined-outer-name
    """Client with seed products and an open session."""
    defaults = [
        Product(name="Biere", sale_price=250, cost_price=100, stock=100, unlimited=False),
        Product(name="Vin", sale_price=300, cost_price=120, stock=50, unlimited=False),
        Product(name="Saucisse", sale_price=400, cost_price=200, stock=80, unlimited=False),
        Product(name="Soft", sale_price=150, cost_price=50, stock=0, unlimited=True),
    ]
    _db.session.add_all(defaults)
    session = Session(status="open")
    _db.session.add(session)
    _db.session.commit()
    return app.test_client()
