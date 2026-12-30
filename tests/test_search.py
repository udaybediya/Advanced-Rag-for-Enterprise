import pytest
from fastapi.testclient import TestClient

from main import app


class FakeRag:
    def __init__(self):
        self.questions = []

    def search(self, question):
        self.questions.append(question)
        return [{"text": "Twenty days", "document_id": 1, "source": "a.pdf", "page": 2, "score": 5.0}]


@pytest.fixture
def rag(monkeypatch):
    rag = FakeRag()
    monkeypatch.setattr(app.state, "rag", rag, raising=False)
    return rag


def test_search_returns_results(rag):
    response = TestClient(app).post("/search", json={"question": "  How much leave? "})

    assert response.status_code == 200
    assert response.json() == [
        {"text": "Twenty days", "document_id": 1, "source": "a.pdf", "page": 2, "score": 5.0}
    ]
    assert rag.questions == ["How much leave?"]


@pytest.mark.parametrize("body", [{}, {"question": "   "}, {"question": "x" * 2001}])
def test_bad_question_is_rejected(rag, body):
    assert TestClient(app).post("/search", json=body).status_code == 422
    assert rag.questions == []
