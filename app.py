import hmac
import os
import secrets
import sqlite3
from datetime import datetime, timedelta

from flask import Flask, abort, render_template, request, session

import db
from config import Config
from routes.admin import admin_bp
from routes.cart import MAX_PER_ITEM, cart_bp, cart_count
from routes.checkout import checkout_bp
from routes.shop import shop_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)

    db.init_app(app)
    app.register_blueprint(shop_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(checkout_bp)
    app.register_blueprint(admin_bp)

    # ---------- template filters ----------

    @app.template_filter("ksh")
    def ksh(value):
        """Format a whole-shilling amount, e.g. 2499 -> 'KSh 2,499'."""
        return f"KSh {value:,}"

    @app.template_filter("order_ref")
    def order_ref(value):
        """Format an order id for customers, e.g. 12 -> 'SE-00012'."""
        return f"SE-{value:05d}"

    @app.template_filter("eat")
    def eat(value):
        """Convert a UTC timestamp from SQLite to East Africa Time (UTC+3)."""
        moment = datetime.strptime(value, "%Y-%m-%d %H:%M:%S") + timedelta(hours=3)
        return moment.strftime("%d %b %Y, %I:%M %p")

    # ---------- security ----------

    @app.before_request
    def csrf_protect():
        """Reject any POST that doesn't carry this session's secret token."""
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            expected = session.get("_csrf_token", "")
            if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
                abort(400)

    # ---------- values available in every template ----------

    @app.context_processor
    def inject_globals():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_hex(16)

        # The footer lists the categories. If the database is unavailable,
        # show no links rather than crashing the page (or the error page).
        try:
            footer_categories = db.get_db().execute(
                "SELECT name, slug FROM categories ORDER BY name"
            ).fetchall()
        except sqlite3.Error:
            footer_categories = []

        return {
            "csrf_token": session["_csrf_token"],
            "cart_count": cart_count(),
            "max_per_item": MAX_PER_ITEM,
            "footer_categories": footer_categories,
        }

    # ---------- error pages ----------

    def render_error(code, title, message):
        return render_template(
            "errors/error.html", code=code, title=title, message=message
        ), code

    @app.errorhandler(400)
    def bad_request(error):
        return render_error(
            400, "We couldn't complete that request",
            "Your session may have expired or the form was invalid. "
            "Please go back, refresh the page and try again.",
        )

    @app.errorhandler(404)
    def not_found(error):
        return render_error(
            404, "Page not found",
            "The page you are looking for doesn't exist or may have moved.",
        )

    @app.errorhandler(405)
    def method_not_allowed(error):
        return render_error(
            405, "That action isn't allowed here",
            "Please go back and try again from the page itself.",
        )

    @app.errorhandler(413)
    def too_large(error):
        return render_error(
            413, "That upload is too large",
            "The maximum size is 2 MB. Please go back and choose a smaller image.",
        )

    @app.errorhandler(500)
    def server_error(error):
        # A standalone page: it must still work if something deeper is broken.
        return render_template("errors/500.html"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)