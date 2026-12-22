import sqlite3

from store import find_user_by_name


def test_find_user_by_name_blocks_sql_injection() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT)")
    conn.execute("INSERT INTO users (username) VALUES ('alice')")
    assert find_user_by_name(conn, "alice") == (1, "alice")
    assert find_user_by_name(conn, "' OR '1'='1") is None
