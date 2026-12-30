from fastapi import APIRouter, Depends

from app.api.dependencies import mainDB

router = APIRouter()


@router.get("/users")
def list_users(db=Depends(mainDB)):
    rows = db.execute("SELECT user_id, name, permission FROM users ORDER BY rowid")
    return [dict(row) for row in rows]
