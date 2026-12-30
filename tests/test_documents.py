from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import main_db, uploads
from app.config.tables import createTables
from main import app


@pytest.fixture
def uploads_folder(tmp_path, monkeypatch):
    """Use a temporary database and uploads folder, never the real ones."""
    folder = tmp_path / "uploads"
    monkeypatch.setattr(main_db, "MAIN_DB_PATH", tmp_path / "MainDB" / "main.db")
    monkeypatch.setattr(uploads, "UPLOADS_FOLDER", folder)
    createTables()
    return folder


class FakeRag:
    def __init__(self):
        self.indexed, self.removed, self.readable = [], [], True

    def index(self, document_id, name, path):
        self.indexed.append((document_id, name, path.read_bytes()))
        return self.readable

    def remove(self, document_id):
        self.removed.append(document_id)


@pytest.fixture
def rag(monkeypatch):
    rag = FakeRag()
    monkeypatch.setattr(app.state, "rag", rag, raising=False)
    return rag


@pytest.fixture
def client(uploads_folder, rag):
    # Not used as a context manager, so the real models aren't loaded
    return TestClient(app, raise_server_exceptions=False)


def post_file(client, user_id, name="notes.txt", content=b"hello world"):
    return client.post("/documents", files={"file": (name, content)}, data={"user_id": user_id})


def delete(client, document_id, user_id="ceo"):
    return client.delete(f"/documents/{document_id}", params={"user_id": user_id})


def upload(client, name="notes.txt", content=b"hello world"):
    response = post_file(client, "ceo", name, content)
    assert response.status_code == 201
    return response.json()["id"]


def test_upload_indexes_the_stored_file_under_its_original_name(client, rag):
    response = post_file(client, "ceo", "notes.txt", b"hello world")

    assert response.json()["searchable"] is True
    assert rag.indexed == [(response.json()["id"], "notes.txt", b"hello world")]


def test_unreadable_document_is_kept_but_reported(client, rag):
    rag.readable = False

    response = post_file(client, "ceo")

    assert response.status_code == 201
    assert response.json()["searchable"] is False
    assert "can't be searched" in response.json()["message"]
    assert len(client.get("/documents").json()) == 1


def test_delete_removes_the_chunks(client, rag):
    document_id = upload(client)

    delete(client, document_id)

    assert rag.removed == [document_id]


def test_nothing_is_deleted_when_the_chunks_cannot_be_removed(client, rag, uploads_folder, monkeypatch):
    document_id = upload(client)

    def refuse(document_id):
        raise RuntimeError("RagDB is locked")

    monkeypatch.setattr(rag, "remove", refuse)

    assert delete(client, document_id).status_code == 500
    assert [row["id"] for row in client.get("/documents").json()] == [document_id]
    assert len(list(uploads_folder.iterdir())) == 1


def test_file_returns_the_uploaded_bytes(client):
    document_id = upload(client, "report.pdf", b"%PDF-1.4 test")

    response = client.get(f"/documents/{document_id}/file")

    assert response.status_code == 200
    assert response.content == b"%PDF-1.4 test"


@pytest.mark.parametrize(
    ("name", "content_type"),
    [
        ("a.pdf", "application/pdf"),
        ("a.txt", "text/plain; charset=utf-8"),
        ("a.md", "text/markdown; charset=utf-8"),
        ("a.csv", "text/csv; charset=utf-8"),
        ("a.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ],
)
def test_file_has_the_right_content_type(client, name, content_type):
    response = client.get(f"/documents/{upload(client, name)}/file")

    assert response.headers["content-type"] == content_type
    assert response.headers["x-content-type-options"] == "nosniff"


def test_file_opens_in_the_browser_under_its_original_name(client):
    response = client.get(f"/documents/{upload(client, 'report.pdf')}/file")

    assert response.headers["content-disposition"] == 'inline; filename="report.pdf"'


def test_file_of_unknown_document_is_404(client):
    response = client.get("/documents/999/file")

    assert response.status_code == 404
    assert response.json()["detail"] == "This document doesn't exist."


def test_file_missing_from_disk_is_404(client, uploads_folder):
    document_id = upload(client)
    next(uploads_folder.iterdir()).unlink()

    response = client.get(f"/documents/{document_id}/file")

    assert response.status_code == 404
    assert response.json()["detail"] == "This document's file is missing on the server."


def test_delete_removes_only_that_row_and_file(client, uploads_folder):
    kept = upload(client, "same.txt", b"keep me")
    deleted = upload(client, "same.txt", b"delete me")

    response = delete(client, deleted)

    assert response.status_code == 204
    assert [row["id"] for row in client.get("/documents").json()] == [kept]
    assert [path.read_bytes() for path in uploads_folder.iterdir()] == [b"keep me"]


def test_delete_unknown_document_is_404(client):
    response = delete(client, 999)

    assert response.status_code == 404
    assert response.json()["detail"] == "This document doesn't exist."


def test_delete_works_when_the_file_is_already_gone(client, uploads_folder):
    document_id = upload(client)
    next(uploads_folder.iterdir()).unlink()

    assert delete(client, document_id).status_code == 204
    assert client.get("/documents").json() == []


def test_delete_keeps_the_row_when_the_file_cannot_be_removed(client, monkeypatch):
    document_id = upload(client)

    def refuse(self, missing_ok=False):
        raise PermissionError("file is locked")

    monkeypatch.setattr(Path, "unlink", refuse)

    assert delete(client, document_id).status_code == 500
    assert [row["id"] for row in client.get("/documents").json()] == [document_id]


@pytest.mark.parametrize("user_id", ["ceo", "hr"])
def test_admin_and_editor_can_upload_and_delete(client, user_id):
    response = post_file(client, user_id)

    assert response.status_code == 201
    assert delete(client, response.json()["id"], user_id).status_code == 204


@pytest.mark.parametrize(("user_id", "status"), [("emp1", 403), ("emp2", 403), ("nobody", 400)])
def test_other_users_cannot_upload(client, uploads_folder, user_id, status):
    assert post_file(client, user_id).status_code == status
    assert client.get("/documents").json() == []
    assert not uploads_folder.exists() or list(uploads_folder.iterdir()) == []


@pytest.mark.parametrize(("user_id", "status"), [("emp1", 403), ("emp2", 403), ("nobody", 400)])
def test_other_users_cannot_delete(client, uploads_folder, user_id, status):
    document_id = upload(client)

    assert delete(client, document_id, user_id).status_code == status
    assert [row["id"] for row in client.get("/documents").json()] == [document_id]
    assert len(list(uploads_folder.iterdir())) == 1


def test_delete_without_a_user_is_rejected(client):
    document_id = upload(client)

    assert client.delete(f"/documents/{document_id}").status_code == 422
    assert [row["id"] for row in client.get("/documents").json()] == [document_id]


def test_permission_is_read_from_the_database(client):
    with closing(main_db.getMainDB()) as db, db:
        db.execute("UPDATE users SET permission = 'editor' WHERE user_id = 'emp1'")
        db.execute("UPDATE users SET permission = 'viewer' WHERE user_id = 'hr'")

    assert post_file(client, "emp1").status_code == 201
    assert post_file(client, "hr").status_code == 403
