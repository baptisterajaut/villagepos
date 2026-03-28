"""Pytest fixtures for VillagePOS tests."""
import pytest
from app import create_app
from models import db as _db, Product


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
        Product(name="Biere", price=2.50, stock=100, unlimited=False),
        Product(name="Vin", price=3.00, stock=50, unlimited=False),
        Product(name="Saucisse", price=4.00, stock=80, unlimited=False),
        Product(name="Soft", price=1.50, stock=0, unlimited=True),
    ]
    _db.session.add_all(defaults)
    _db.session.commit()
    return app.test_client()
