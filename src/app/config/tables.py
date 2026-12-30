from contextlib import closing

from app.config.main_db import getMainDB

TABLES = """
CREATE TABLE IF NOT EXISTS users (
    user_id    TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    permission TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    size          INTEGER NOT NULL,  -- bytes
    type          TEXT NOT NULL,
    path          TEXT NOT NULL,
    uploaded_by   TEXT NOT NULL REFERENCES users(user_id),
    uploaded_time TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))  -- UTC
);
"""

# admin and editor can upload and delete documents, viewer can only view them
USERS = [
    ("ceo", "CEO", "admin"),
    ("hr", "HR", "editor"),
    ("emp1", "EMP1", "viewer"),
    ("emp2", "EMP2", "viewer"),
]


def createTables():
    """Create the tables and the 4 users if missing. Existing rows are not changed."""
    with closing(getMainDB()) as connection:
        connection.executescript(TABLES)
        with connection:
            connection.executemany(
                "INSERT OR IGNORE INTO users (user_id, name, permission) VALUES (?, ?, ?)",
                USERS,
            )
