import sqlite3
import os

# Resolve the database path relative to this file so it always lands in BACKEND/
DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'banking.db')


def get_db_connection():
    """
    Open and return a connection to the SQLite database.
    Rows are returned as sqlite3.Row objects so columns can be accessed by name.
    The caller is responsible for closing the connection.
    """
    conn = sqlite3.connect(os.path.abspath(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
