import httpx
import pytest
from fastapi.testclient import TestClient
from groq import APIStatusError
from langchain_core.messages import AIMessage

from app.chat.chat_pipeline import CHAT_LIMIT, ChatPipeline
from app.chat.choice import SEARCH_LIMIT, needsRag
from app.model.main_model import MainModel, MainModelError
from main import app

CHUNK = {"text": "Twenty days of leave", "document_id": 1, "source": "a.pdf", "page": 2, "score": 5.0}


class FakeChoiceModel:
    """Answers like Laya: a probability for each place the answer could be."""

    def __init__(self, score):
        self.score = score

    def predict(self, message, questions):
        (name, question), = questions.items()
        probabilities = dict.fromkeys(question["criteria"], 0.0)
        probabilities["company_files"] = self.score
        return {"answers": {name: {"probabilities": probabilities}}}


class BrokenChoiceModel:
    def predict(self, message, questions):
        raise RuntimeError("out of memory")


class FakeRag:
    def __init__(self, chunks=(CHUNK,)):
        self.chunks = list(chunks)
        self.questions = []

    def search(self, question):
        self.questions.append(question)
        return self.chunks


class FakeMainModel:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    def answer(self, system_prompt, message, history=()):
        self.calls.append((system_prompt, message))
        self.history = list(history)
        if self.error:
            raise self.error
        return "An answer"


class FakeClient:
    """Stands in for ChatGroq."""

    def __init__(self, content=None, error=None):
        self.content, self.error = content, error

    def invoke(self, messages):
        self.messages = messages
        if self.error:
            raise self.error
        return AIMessage(self.content)


def groq_error(status):
    request = httpx.Request("POST", "https://example.com")
    return APIStatusError("secret detail", response=httpx.Response(status, request=request), body=None)


@pytest.mark.parametrize(
    "score, expected", [(0.9, True), (SEARCH_LIMIT, True), (SEARCH_LIMIT - 0.01, False)]
)
def test_choice_model_decides(score, expected):
    assert needsRag("a message", FakeChoiceModel(score)) is expected


def test_broken_choice_model_means_search():
    assert needsRag("a message", BrokenChoiceModel()) is True


def test_document_question_uses_rag():
    rag, main_model = FakeRag(), FakeMainModel()
    reply = ChatPipeline(FakeChoiceModel(0.9), rag, main_model).reply("How much leave?")

    assert reply == {
        "answer": "An answer",
        "used_rag": True,
        "sources": [{"document_id": 1, "source": "a.pdf", "page": 2}],
        "chat_full": False,
    }
    assert rag.questions == ["How much leave?"]
    system_prompt, message = main_model.calls[0]
    assert "Twenty days of leave" in system_prompt and "a.pdf, page 2" in system_prompt
    assert message == "How much leave?"


def test_general_message_skips_rag():
    rag, main_model = FakeRag(), FakeMainModel()
    reply = ChatPipeline(FakeChoiceModel(0.0), rag, main_model).reply("Hello")

    assert reply == {"answer": "An answer", "used_rag": False, "sources": [], "chat_full": False}
    assert rag.questions == []
    assert "<excerpt" not in main_model.calls[0][0]


def test_page_is_listed_once_when_two_chunks_share_it():
    rag = FakeRag([CHUNK, {**CHUNK, "text": "Ten sick days"}])
    reply = ChatPipeline(FakeChoiceModel(0.9), rag, FakeMainModel()).reply("Leave?")
    assert len(reply["sources"]) == 1


def test_no_matching_documents_is_told_to_the_model():
    main_model = FakeMainModel()
    reply = ChatPipeline(FakeChoiceModel(0.9), FakeRag([]), main_model).reply("Leave?")
    assert reply["sources"] == []
    assert "No matching excerpts were found" in main_model.calls[0][0]


def test_main_model_sends_prompt_and_returns_text():
    client = FakeClient("  Hi there \n")
    assert MainModel(client).answer("Be kind", "Hello") == "Hi there"
    assert client.messages == [
        {"role": "system", "content": "Be kind"},
        {"role": "user", "content": "Hello"},
    ]


@pytest.mark.parametrize(
    "client, status",
    [
        (FakeClient(error=groq_error(401)), 503),
        (FakeClient(error=groq_error(413)), 413),
        (FakeClient(error=groq_error(429)), 503),
        (FakeClient(error=groq_error(500)), 502),
        (FakeClient(error=TimeoutError("slow")), 502),
        (FakeClient(content=""), 502),
        (FakeClient(content="  "), 502),
    ],
)
def test_main_model_failure(client, status):
    with pytest.raises(MainModelError) as caught:
        MainModel(client).answer("prompt", "Hello")
    assert caught.value.status == status
    assert "secret detail" not in str(caught.value)


def use_chat(monkeypatch, main_model):
    pipeline = ChatPipeline(FakeChoiceModel(0.9), FakeRag(), main_model)
    monkeypatch.setattr(app.state, "chat", pipeline, raising=False)
    return TestClient(app)


def test_chat_endpoint(monkeypatch):
    main_model = FakeMainModel()
    response = use_chat(monkeypatch, main_model).post("/chat", json={"message": "  Leave? "})
    assert response.status_code == 200
    assert response.json() == {
        "answer": "An answer",
        "used_rag": True,
        "sources": [{"document_id": 1, "source": "a.pdf", "page": 2}],
        "chat_full": False,
    }
    assert main_model.calls[0][1] == "Leave?"


def test_chat_endpoint_reports_main_model_failure(monkeypatch):
    client = use_chat(monkeypatch, FakeMainModel(MainModelError("No answer.", 502)))
    response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 502
    assert response.json() == {"detail": "No answer."}


@pytest.mark.parametrize("body", [{}, {"message": "   "}, {"message": "x" * 2001}])
def test_bad_message_is_rejected(monkeypatch, body):
    main_model = FakeMainModel()
    assert use_chat(monkeypatch, main_model).post("/chat", json=body).status_code == 422
    assert main_model.calls == []


HISTORY = [
    {"question": "Hello", "answer": "Hi"},
    {"question": "How much leave?", "answer": "Twenty days"},
]


class KeywordChoiceModel(FakeChoiceModel):
    """Asks for the documents only when the text contains the keyword."""

    def __init__(self, keyword):
        self.keyword = keyword

    def predict(self, message, questions):
        self.score = 0.9 if self.keyword in message else 0.0
        return super().predict(message, questions)


def test_main_model_gets_history_before_the_message():
    client = FakeClient("Thirty")
    MainModel(client).answer("Be kind", "And managers?", HISTORY)
    assert client.messages == [
        {"role": "system", "content": "Be kind"},
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi"},
        {"role": "user", "content": "How much leave?"},
        {"role": "assistant", "content": "Twenty days"},
        {"role": "user", "content": "And managers?"},
    ]


def test_follow_up_is_searched_with_the_previous_question():
    rag, main_model = FakeRag(), FakeMainModel()
    pipeline = ChatPipeline(KeywordChoiceModel("leave"), rag, main_model)
    assert pipeline.reply("And managers?", HISTORY)["used_rag"] is True
    assert rag.questions == ["And managers?\nHow much leave?"]
    assert main_model.calls[0][1] == "And managers?"
    assert main_model.history == HISTORY


def test_previous_question_cannot_hide_a_document_question():
    class AloneOnly(FakeChoiceModel):
        def predict(self, message, questions):
            self.score = 0.9 if message == "Bonus?" else 0.0
            return super().predict(message, questions)

    assert ChatPipeline(AloneOnly(0), FakeRag(), FakeMainModel()).reply("Bonus?", HISTORY)["used_rag"]


@pytest.mark.parametrize("missing, full", [(0, True), (1, False)])
def test_chat_is_full_at_the_limit(missing, full):
    # "Hello" and "An answer" are part of the chat too
    old = CHAT_LIMIT - len("Hello") - len("An answer") - missing
    history = [{"question": "q", "answer": "a" * (old - 1)}]
    reply = ChatPipeline(FakeChoiceModel(0), FakeRag(), FakeMainModel()).reply("Hello", history)
    assert reply["chat_full"] is full


def test_chat_endpoint_passes_history(monkeypatch):
    main_model = FakeMainModel()
    body = {"message": "And managers?", "history": HISTORY}
    assert use_chat(monkeypatch, main_model).post("/chat", json=body).status_code == 200
    assert main_model.history == HISTORY


def test_chat_endpoint_rejects_a_full_chat(monkeypatch):
    main_model = FakeMainModel()
    body = {"message": "Hi", "history": [{"question": "q", "answer": "a" * CHAT_LIMIT}]}
    response = use_chat(monkeypatch, main_model).post("/chat", json=body)
    assert response.status_code == 413
    assert "start a new chat" in response.json()["detail"]
    assert main_model.calls == []
