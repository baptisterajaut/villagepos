"""Page routes blueprint for VillagePOS."""
from flask import Blueprint, render_template, current_app

pages = Blueprint("pages", __name__)


@pages.route("/admin")
def admin():
    """Render the admin page."""
    return render_template("admin.html")


@pages.route("/caisse")
def caisse():
    """Render the caisse (register) page."""
    return render_template("caisse.html")


@pages.route("/bar")
def bar_page():
    """Render the bar page."""
    return render_template("bar.html")


@pages.route("/dashboard")
def dashboard():
    """Render the dashboard page."""
    return render_template("dashboard.html")


@pages.route("/display")
def display():
    """Render the display page (demo mode only)."""
    if current_app.config["APP_MODE"] != "demo":
        return "Display is only available in demo mode", 403
    return render_template("display.html")
