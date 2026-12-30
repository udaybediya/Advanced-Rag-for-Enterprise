from pathlib import Path
import sqlite3

# Absolute path, so the same file is used whichever folder the backend starts from
MAIN_DB_PATH = Path(__file__).resolve().parents[2] / "MainDB" / "main.db"


def getMainDB():
    """Open the main SQLite database, creating an empty one on the first run.

    Open one connection per request and close it when the request ends.
    """
    try:
        MAIN_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        # FastAPI may open and use a request's connection on different threads
        connection = sqlite3.connect(MAIN_DB_PATH, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection
    except Exception as e:
        print(f"An error occurred while initializing the main database: {e}")
        raise
