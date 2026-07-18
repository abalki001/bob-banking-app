from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
)
from services.auth_service import verify_credentials

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form (GET) or process submitted credentials (POST)."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        customer = verify_credentials(username, password)

        if customer:
            session.clear()
            session["customer_id"] = customer["id"]
            session["customer_name"] = customer["name"]
            return redirect(url_for("account.dashboard"))

        flash("Invalid username or password.", "error")
        return render_template("login.html")

    # GET — just render the form (clear any stale session)
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    """Destroy the session and send the customer back to the login page."""
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
