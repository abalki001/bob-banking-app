from database.db import get_db_connection


# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def _parse_amount(raw: str) -> tuple[float | None, str | None]:
    """
    Convert the raw form string to a positive float.
    Returns (amount, None) on success or (None, error_message) on failure.
    """
    if not raw or not raw.strip():
        return None, "Amount is required."
    try:
        amount = float(raw.strip())
    except ValueError:
        return None, "Amount must be a number."
    if amount <= 0:
        return None, "Amount must be greater than zero."
    return amount, None


# ─────────────────────────────────────────────
#  Read
# ─────────────────────────────────────────────

def get_account(customer_id: int) -> dict | None:
    """
    Fetch the customer's name and current balance from the database.
    Returns a dict with 'name' and 'balance', or None if not found.
    """
    conn = get_db_connection()
    row = conn.execute(
        "SELECT name, balance FROM customers WHERE id = ?",
        (customer_id,),
    ).fetchone()
    conn.close()

    if row is None:
        return None
    return {"name": row["name"], "balance": row["balance"]}


# ─────────────────────────────────────────────
#  Deposit
# ─────────────────────────────────────────────

def deposit(customer_id: int, raw_amount: str) -> dict:
    """
    Validate and apply a deposit.

    Returns:
        {'success': True,  'balance': <new_balance>}
        {'success': False, 'error':   <message>}
    """
    amount, error = _parse_amount(raw_amount)
    if error:
        return {"success": False, "error": error}

    conn = get_db_connection()
    conn.execute(
        "UPDATE customers SET balance = balance + ? WHERE id = ?",
        (amount, customer_id),
    )
    conn.execute(
        "INSERT INTO transactions (customer_id, type, amount) VALUES (?, 'deposit', ?)",
        (customer_id, amount),
    )
    conn.commit()

    new_balance = conn.execute(
        "SELECT balance FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()["balance"]
    conn.close()

    return {"success": True, "balance": new_balance}


# ─────────────────────────────────────────────
#  Withdrawal
# ─────────────────────────────────────────────

def withdraw(customer_id: int, raw_amount: str) -> dict:
    """
    Validate and apply a withdrawal.

    Returns:
        {'success': True,  'balance': <new_balance>}
        {'success': False, 'error':   <message>}
    """
    amount, error = _parse_amount(raw_amount)
    if error:
        return {"success": False, "error": error}

    conn = get_db_connection()

    # Always fetch balance live — never trust a session-cached value
    row = conn.execute(
        "SELECT balance FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()

    if row is None:
        conn.close()
        return {"success": False, "error": "Account not found."}

    current_balance = row["balance"]

    if amount > current_balance:
        conn.close()
        return {"success": False, "error": "Insufficient funds."}

    conn.execute(
        "UPDATE customers SET balance = balance - ? WHERE id = ?",
        (amount, customer_id),
    )
    conn.execute(
        "INSERT INTO transactions (customer_id, type, amount) VALUES (?, 'withdrawal', ?)",
        (customer_id, amount),
    )
    conn.commit()

    new_balance = conn.execute(
        "SELECT balance FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()["balance"]
    conn.close()

    return {"success": True, "balance": new_balance}
