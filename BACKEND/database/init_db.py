"""
init_db.py — Run once before starting the Flask server.
Creates the customers and transactions tables and seeds two test customers.

Usage (from BACKEND/):
    python database/init_db.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash
from database.db import get_db_connection


def init_db():
    conn = get_db_connection()

    # ------------------------------------------------------------------ schema
    conn.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    NOT NULL UNIQUE,
            password TEXT    NOT NULL,
            name     TEXT    NOT NULL,
            balance  REAL    NOT NULL DEFAULT 0.0
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            type        TEXT    NOT NULL CHECK(type IN ('deposit', 'withdrawal')),
            amount      REAL    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    # ------------------------------------------------------------------ seeds
    seeds = [
        ("alice",   generate_password_hash("password123"), "Alice Johnson", 2500.00),
        ("bob",     generate_password_hash("securepass"),  "Bob Smith",     1000.00),
    ]

    for username, hashed_pw, name, balance in seeds:
        conn.execute(
            """
            INSERT OR IGNORE INTO customers (username, password, name, balance)
            VALUES (?, ?, ?, ?)
            """,
            (username, hashed_pw, name, balance),
        )

    conn.commit()
    conn.close()
    print("Database initialised successfully.")


if __name__ == "__main__":
    init_db()
