"""
test_auth.py — Unit tests for the authentication service.

The test fixture creates an in-memory SQLite database with the same
schema as production and seeds one known customer so tests are
fully deterministic and require no file system state.
"""

import sqlite3
import pytest
from werkzeug.security import generate_password_hash

# ── Patch db.get_db_connection to use an in-memory database ──────────────────
import database.db as db_module
import services.auth_service as auth_service_module


class _NoCloseConn:
    """Wraps a sqlite3 connection and suppresses close() calls."""
    def __init__(self, conn):
        self._conn = conn

    def close(self):
        pass

    def __getattr__(self, name):
        return getattr(self._conn, name)


@pytest.fixture(autouse=True)
def in_memory_db(monkeypatch):
    """
    Replace the real get_db_connection with one that returns an
    in-memory SQLite connection pre-populated with test data.
    Each test gets a fresh database.
    """
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute("""
        CREATE TABLE customers (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            name     TEXT NOT NULL,
            balance  REAL NOT NULL DEFAULT 0.0
        )
    """)
    conn.execute("""
        CREATE TABLE transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            type        TEXT NOT NULL,
            amount      REAL NOT NULL,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)
    conn.execute(
        "INSERT INTO customers (username, password, name, balance) VALUES (?, ?, ?, ?)",
        ("alice", generate_password_hash("password123"), "Alice Johnson", 1000.0),
    )
    conn.commit()

    # Patch both the db module AND the service module's local binding.
    factory = lambda: _NoCloseConn(conn)
    monkeypatch.setattr(db_module, "get_db_connection", factory)
    monkeypatch.setattr(auth_service_module, "get_db_connection", factory)
    yield conn
    conn.close()


# ── Tests ─────────────────────────────────────────────────────────────────────

from services.auth_service import verify_credentials


def test_valid_credentials_returns_customer():
    result = verify_credentials("alice", "password123")
    assert result is not None
    assert result["name"] == "Alice Johnson"
    assert "id" in result


def test_wrong_password_returns_none():
    result = verify_credentials("alice", "wrongpass")
    assert result is None


def test_unknown_username_returns_none():
    result = verify_credentials("nobody", "password123")
    assert result is None


def test_empty_username_returns_none():
    result = verify_credentials("", "password123")
    assert result is None


def test_empty_password_returns_none():
    result = verify_credentials("alice", "")
    assert result is None


def test_both_empty_returns_none():
    result = verify_credentials("", "")
    assert result is None
