from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
)
from services.account_service import get_account, deposit, withdraw

account_bp = Blueprint("account", __name__)


def _require_login():
    """Return a redirect if the customer is not logged in, otherwise None."""
    if "customer_id" not in session:
        flash("Please log in to access that page.", "error")
        return redirect(url_for("auth.login"))
    return None


# ─────────────────────────────────────────────
#  Dashboard
# ─────────────────────────────────────────────

@account_bp.route("/dashboard")
def dashboard():
    guard = _require_login()
    if guard:
        return guard

    account = get_account(session["customer_id"])
    return render_template(
        "dashboard.html",
        customer_name=account["name"],
        balance=account["balance"],
    )


# ─────────────────────────────────────────────
#  Deposit
# ─────────────────────────────────────────────

@account_bp.route("/deposit", methods=["GET", "POST"])
def deposit_funds():
    guard = _require_login()
    if guard:
        return guard

    if request.method == "POST":
        result = deposit(session["customer_id"], request.form.get("amount", ""))
        if result["success"]:
            flash(
                f"Deposit successful. New balance: ${result['balance']:,.2f}",
                "success",
            )
            return redirect(url_for("account.dashboard"))

        flash(result["error"], "error")
        return render_template("deposit.html")

    return render_template("deposit.html")


# ─────────────────────────────────────────────
#  Withdrawal
# ─────────────────────────────────────────────

@account_bp.route("/withdraw", methods=["GET", "POST"])
def withdraw_funds():
    guard = _require_login()
    if guard:
        return guard

    if request.method == "POST":
        amount = request.form.get("amount", "")

        if not amount:
            flash("Amount is required", "error")
            return render_template("withdraw.html")

        try:
            amount = float(amount)
        except ValueError:
            flash("Amount must be greater than zero", "error")
            return render_template("withdraw.html")

        if amount <= 0:
            flash("Amount must be greater than zero", "error")
            return render_template("withdraw.html")

        result = withdraw(session["customer_id"], str(amount))
        if result["success"]:
            flash(
                f"Withdrawal successful. New balance: ${result['balance']:,.2f}",
                "success",
            )
            return redirect(url_for("account.dashboard"))

        if "Insufficient" in result.get("error", ""):
            flash("Insufficient funds", "error")
        else:
            flash(result["error"], "error")
        return render_template("withdraw.html")

    return render_template("withdraw.html")
