"""
test_account.py — Unit tests for the account service (deposit & withdrawal).

Uses the same in-memory database fixture pattern as test_auth.py.
"""

import sqlite3
import pytest
from werkzeug.security import generate_password_hash

import database.db as db_module
import services.account_service as account_service_module


SEED_BALANCE = 500.0
SEED_NAME = "Alice Johnson"


class _NoCloseConn:
    """
    Wraps a sqlite3 connection and suppresses close() calls.
    This lets the service code call conn.close() without destroying
    the shared in-memory database that the test fixture still needs.
    """
    def __init__(self, conn):
        self._conn = conn

    def close(self):
        pass  # intentionally suppressed

    def __getattr__(self, name):
        return getattr(self._conn, name)


@pytest.fixture(autouse=True)
def in_memory_db(monkeypatch):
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
        ("alice", generate_password_hash("pw"), SEED_NAME, SEED_BALANCE),
    )
    conn.commit()

    # Patch both the db module AND the service module's imported reference,
    # because `from database.db import get_db_connection` binds a local name
    # at import time that won't see a patch on the originating module.
    factory = lambda: _NoCloseConn(conn)
    monkeypatch.setattr(db_module, "get_db_connection", factory)
    monkeypatch.setattr(account_service_module, "get_db_connection", factory)
    yield conn
    conn.close()


def _get_balance(conn, customer_id=1):
    return conn.execute(
        "SELECT balance FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()["balance"]


def _tx_count(conn, customer_id=1):
    return conn.execute(
        "SELECT COUNT(*) as c FROM transactions WHERE customer_id = ?", (customer_id,)
    ).fetchone()["c"]


from services.account_service import deposit, withdraw, get_account


# ── get_account ───────────────────────────────────────────────────────────────

def test_get_account_returns_name_and_balance():
    account = get_account(1)
    assert account["name"] == SEED_NAME
    assert account["balance"] == SEED_BALANCE


def test_get_account_unknown_id_returns_none():
    assert get_account(999) is None


# ── deposit ───────────────────────────────────────────────────────────────────

def test_deposit_increases_balance(in_memory_db):
    result = deposit(1, "100")
    assert result["success"] is True
    assert _get_balance(in_memory_db) == SEED_BALANCE + 100


def test_deposit_inserts_transaction_row(in_memory_db):
    deposit(1, "50")
    assert _tx_count(in_memory_db) == 1


def test_deposit_zero_returns_error(in_memory_db):
    result = deposit(1, "0")
    assert result["success"] is False
    assert _get_balance(in_memory_db) == SEED_BALANCE


def test_deposit_negative_returns_error(in_memory_db):
    result = deposit(1, "-50")
    assert result["success"] is False
    assert _get_balance(in_memory_db) == SEED_BALANCE


def test_deposit_non_numeric_returns_error(in_memory_db):
    result = deposit(1, "abc")
    assert result["success"] is False
    assert _get_balance(in_memory_db) == SEED_BALANCE


def test_deposit_empty_string_returns_error(in_memory_db):
    result = deposit(1, "")
    assert result["success"] is False


# ── withdraw ──────────────────────────────────────────────────────────────────

def test_withdraw_decreases_balance(in_memory_db):
    result = withdraw(1, "200")
    assert result["success"] is True
    assert _get_balance(in_memory_db) == SEED_BALANCE - 200


def test_withdraw_exact_balance_succeeds(in_memory_db):
    result = withdraw(1, str(SEED_BALANCE))
    assert result["success"] is True
    assert _get_balance(in_memory_db) == 0.0


def test_withdraw_inserts_transaction_row(in_memory_db):
    withdraw(1, "100")
    assert _tx_count(in_memory_db) == 1


def test_withdraw_exceeds_balance_returns_error(in_memory_db):
    result = withdraw(1, str(SEED_BALANCE + 1))
    assert result["success"] is False
    assert "Insufficient" in result["error"]
    assert _get_balance(in_memory_db) == SEED_BALANCE  # unchanged


def test_withdraw_zero_returns_error(in_memory_db):
    result = withdraw(1, "0")
    assert result["success"] is False


def test_withdraw_negative_returns_error(in_memory_db):
    result = withdraw(1, "-100")
    assert result["success"] is False


def test_withdraw_non_numeric_returns_error(in_memory_db):
    result = withdraw(1, "xyz")
    assert result["success"] is False
