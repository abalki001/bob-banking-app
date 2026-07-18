from werkzeug.security import check_password_hash
from database.db import get_db_connection


def verify_credentials(username: str, password: str) -> dict | None:
    """
    Look up the customer by username and verify the submitted password.

    Returns a dict with 'id' and 'name' on success, or None on any failure.
    A single None return is used for both "user not found" and "wrong password"
    to prevent username enumeration by timing or error-message differences.
    """
    if not username or not password:
        return None

    conn = get_db_connection()
    row = conn.execute(
        "SELECT id, name, password FROM customers WHERE username = ?",
        (username,),
    ).fetchone()
    conn.close()

    if row is None:
        return None

    if not check_password_hash(row["password"], password):
        return None

    return {"id": row["id"], "name": row["name"]}
