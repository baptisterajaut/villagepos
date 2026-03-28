"""Flask application factory and SSE broadcast hub for VillagePOS."""
import os
import queue

from flask import Flask

from models import db, Product

sse_listeners: list[queue.Queue] = []


def create_app():
    """Create and configure the Flask application."""
    flask_app = Flask(__name__)
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///villagepos.db"
    flask_app.config["APP_MODE"] = os.environ.get("APP_MODE", "demo")

    db.init_app(flask_app)

    from routes.products import products_bp  # pylint: disable=import-outside-toplevel
    flask_app.register_blueprint(products_bp)

    from routes.orders import orders_bp  # pylint: disable=import-outside-toplevel
    flask_app.register_blueprint(orders_bp)

    from routes.sessions import sessions_bp  # pylint: disable=import-outside-toplevel
    flask_app.register_blueprint(sessions_bp)

    from routes.pages import pages  # pylint: disable=import-outside-toplevel
    flask_app.register_blueprint(pages)

    from i18n import load_translations, translate  # pylint: disable=import-outside-toplevel
    from flask import request as flask_request  # pylint: disable=import-outside-toplevel

    @flask_app.context_processor
    def inject_i18n():
        lang = flask_request.args.get("lang") or flask_request.cookies.get("lang") or "fr"
        translations = load_translations(lang, use_cache=not flask_app.debug)
        return {"t": lambda key: translate(translations, key), "lang": lang}

    with flask_app.app_context():
        db.create_all()
        seed_products()

    return flask_app


def seed_products():
    """Seed default products if the table is empty."""
    if Product.query.count() == 0:
        defaults = [
            Product(name="Biere", sale_price=250, cost_price=None, stock=100, unlimited=False),
            Product(name="Vin", sale_price=300, cost_price=None, stock=50, unlimited=False),
            Product(name="Saucisse", sale_price=400, cost_price=None, stock=80, unlimited=False),
            Product(name="Soft", sale_price=150, cost_price=None, stock=0, unlimited=True),
        ]
        db.session.add_all(defaults)
        db.session.commit()


def broadcast(event: str, data: str):
    """Push an SSE event to all connected listeners, pruning dead queues."""
    dead = []
    for q in sse_listeners:
        try:
            q.put_nowait((event, data))
        except queue.Full:
            dead.append(q)
    for q in dead:
        sse_listeners.remove(q)


def _get_ssl_context():
    """Return a persistent self-signed SSL context, or None if SSL is not enabled."""
    if not os.environ.get("SSL"):
        return None
    cert_path = os.path.join(os.path.dirname(__file__), "instance", "cert.pem")
    key_path = os.path.join(os.path.dirname(__file__), "instance", "key.pem")
    if not (os.path.exists(cert_path) and os.path.exists(key_path)):
        from OpenSSL import crypto  # pylint: disable=import-outside-toplevel
        key = crypto.PKey()
        key.generate_key(crypto.TYPE_RSA, 2048)
        cert = crypto.X509()
        cert.get_subject().CN = "villagepos"
        cert.set_serial_number(1000)
        cert.gmtime_adj_notBefore(0)
        cert.gmtime_adj_notAfter(365 * 24 * 60 * 60)
        cert.set_issuer(cert.get_subject())
        cert.set_pubkey(key)
        cert.sign(key, "sha256")
        os.makedirs(os.path.dirname(cert_path), exist_ok=True)
        with open(cert_path, "wb") as f:
            f.write(crypto.dump_certificate(crypto.FILETYPE_PEM, cert))
        with open(key_path, "wb") as f:
            f.write(crypto.dump_privatekey(crypto.FILETYPE_PEM, key))
    return (cert_path, key_path)


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True,
            ssl_context=_get_ssl_context())
