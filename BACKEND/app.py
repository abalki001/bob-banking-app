"""
app.py — Flask application entry point.

Start the app (from BACKEND/):
    python database/init_db.py   # first run only
    flask run
"""

import os
from flask import Flask, redirect, url_for

from controllers.auth_controller import auth_bp
from controllers.account_controller import account_bp


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), '..', 'FRONTEND', 'templates'),
    )

    # ── Security ──────────────────────────────────────────────────────────────
    # In production, load this from an environment variable — never hard-code it.
    app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")

    # ── Blueprints ────────────────────────────────────────────────────────────
    app.register_blueprint(auth_bp)
    app.register_blueprint(account_bp)

    # ── Root redirect ─────────────────────────────────────────────────────────
    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    # ── Generic 500 error page ────────────────────────────────────────────────
    @app.errorhandler(500)
    def internal_error(error):
        return "<h2>Something went wrong. Please try again.</h2>", 500

    return app


app = create_app()
