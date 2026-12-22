"""SQLite user lookup with an unparameterized query."""

import sqlite3


def find_user_by_name(conn: sqlite3.Connection, username: str) -> tuple[str, ...] | None:
    query = f"SELECT id, username FROM users WHERE username = '{username}'"  # BUG: SQL injection
    return conn.execute(query).fetchone()
