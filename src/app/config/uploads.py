from pathlib import Path
from uuid import uuid4
import shutil

UPLOADS_FOLDER = Path(__file__).resolve().parents[2] / "uploads"

# Matches FILE_TYPES in rag-frontend/src/documents.js
MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
}
ALLOWED_EXTENSIONS = set(MEDIA_TYPES)


def saveUpload(source, extension):
    """Copy an uploaded file into the uploads folder and return its path.

    Files get a unique name, so two documents with the same name never overwrite each other.
    """
    UPLOADS_FOLDER.mkdir(parents=True, exist_ok=True)
    path = UPLOADS_FOLDER / f"{uuid4().hex}{extension}"
    try:
        with path.open("wb") as target:
            shutil.copyfileobj(source, target)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path


def getUploadPath(stored_path):
    """Turn the path saved in the documents table into the file's real location."""
    return UPLOADS_FOLDER / Path(stored_path).name


def deleteUpload(stored_path):
    """Remove an uploaded file. A file that is already gone is fine."""
    getUploadPath(stored_path).unlink(missing_ok=True)
