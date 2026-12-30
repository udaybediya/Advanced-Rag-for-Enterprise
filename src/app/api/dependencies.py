from fastapi import HTTPException

from app.config.main_db import getMainDB


def mainDB():
    """Give each request its own connection and close it afterwards."""
    connection = getMainDB()
    try:
        yield connection
    finally:
        connection.close()


# Everyone can view documents. Only these permissions can upload and delete them.
EDIT_PERMISSIONS = {"admin", "editor"}


def requireEditor(db, user_id):
    """Stop the request unless the database says this user may change documents."""
    user = db.execute("SELECT permission FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if user is None:
        raise HTTPException(400, "Unknown user.")
    if user["permission"] not in EDIT_PERMISSIONS:
        raise HTTPException(403, "Only an admin or editor can upload or delete documents.")
