from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from app.api.dependencies import mainDB, requireEditor
from app.config.uploads import (
    ALLOWED_EXTENSIONS,
    MEDIA_TYPES,
    deleteUpload,
    getUploadPath,
    saveUpload,
)

router = APIRouter()


def findDocument(db, document_id):
    row = db.execute("SELECT name, path FROM documents WHERE id = ?", (document_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "This document doesn't exist.")
    return row


@router.get("/documents")
def list_documents(db=Depends(mainDB)):
    rows = db.execute(
        "SELECT id, name, size, type, uploaded_by, uploaded_time FROM documents ORDER BY id DESC"
    )
    return [dict(row) for row in rows]


@router.post("/documents", status_code=201)
def upload_document(
    request: Request,
    file: UploadFile = File(...),
    user_id: str = Form(...),
    db=Depends(mainDB),
):
    """Store one file in the uploads folder and record it in the documents table."""
    requireEditor(db, user_id)

    # Some browsers send a full path, keep only the file name
    name = Path((file.filename or "").replace("\\", "/")).name
    extension = Path(name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "This file type isn't supported. Use PDF, DOCX, TXT, MD or CSV.")
    if not file.size:
        raise HTTPException(400, "This file is empty.")

    path = saveUpload(file.file, extension)
    try:
        with db:
            cursor = db.execute(
                "INSERT INTO documents (name, size, type, path, uploaded_by) VALUES (?, ?, ?, ?, ?)",
                (name, file.size, extension.lstrip("."), f"uploads/{path.name}", user_id),
            )
    except Exception:
        path.unlink(missing_ok=True)  # don't keep a file the database doesn't know about
        raise

    # The document is saved by now, so it stays even if the pipeline can't read it
    searchable = request.app.state.rag.index(cursor.lastrowid, name, path)
    message = "Document uploaded successfully"
    if not searchable:
        message = "Document uploaded, but its text couldn't be read, so it can't be searched."

    return {
        "message": message,
        "id": cursor.lastrowid,
        "name": name,
        "searchable": searchable,
    }


@router.get("/documents/{document_id}/file")
def get_document_file(document_id: int, db=Depends(mainDB)):
    """Send a document's file, for previewing it in the browser or downloading it."""
    document = findDocument(db, document_id)
    path = getUploadPath(document["path"])
    if not path.is_file():
        raise HTTPException(404, "This document's file is missing on the server.")

    return FileResponse(
        path,
        media_type=MEDIA_TYPES[path.suffix],
        filename=document["name"],
        content_disposition_type="inline",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: int, user_id: str, request: Request, db=Depends(mainDB)):
    """Remove a document's database row, its chunks in RagDB and its file."""
    requireEditor(db, user_id)
    document = findDocument(db, document_id)
    with db:
        db.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        # Inside the transaction, so the row comes back if either of these fails.
        # Chunks lost to a failed file removal are indexed again at the next start.
        request.app.state.rag.remove(document_id)
        deleteUpload(document["path"])
