import chromadb
import pytest
from helpers import FakeEmbeddingModel, FakeRerankerModel, pdf_bytes

from app.rag.rag_pipeline import RagPipeline


@pytest.fixture
def client(tmp_path):
    return chromadb.PersistentClient(path=str(tmp_path / "RagDB"))


@pytest.fixture
def reranker():
    return FakeRerankerModel()


@pytest.fixture
def rag(client, reranker):
    return RagPipeline(client, FakeEmbeddingModel(), reranker)


@pytest.fixture
def add(rag, tmp_path):
    def add(document_id, content, name="a.txt"):
        path = tmp_path / f"{document_id}-{name}"
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return rag.index(document_id, name, path)

    return add


def texts(rag):
    return sorted(chunk.page_content for chunk in rag.store.allChunks())


def test_search_returns_the_chunk_with_its_source_and_page(rag, add):
    assert add(1, pdf_bytes("Office hours", "Annual leave is twenty days"), "policy.pdf") is True

    best = rag.search("annual leave")[0]

    assert best["text"] == "Annual leave is twenty days"
    assert (best["document_id"], best["source"], best["page"]) == (1, "policy.pdf", 2)
    assert best["score"] == 2


def test_ten_chunks_are_reranked_and_three_returned(rag, add, reranker):
    for i in range(1, 16):
        add(i, f"leave policy number {i}")

    results = rag.search("leave policy")

    assert len(reranker.batches[0]) == 10
    assert len(results) == 3


def test_reranker_decides_the_order(rag, add, reranker, monkeypatch):
    add(1, "leave leave leave")
    add(2, "leave once")
    monkeypatch.setattr(
        reranker, "predict", lambda pairs: [1.0 if "once" in text else 0.0 for _, text in pairs]
    )

    assert [r["document_id"] for r in rag.search("leave")] == [2, 1]


def test_keyword_search_finds_an_exact_code_that_meaning_search_misses(rag, add, monkeypatch):
    for i in range(1, 30):
        add(i, f"general text {i}")
    add(50, "form HR-7731")
    monkeypatch.setattr(rag.store, "search", lambda question, limit: [])

    assert [r["document_id"] for r in rag.search("7731")] == [50]


def test_meaning_search_works_when_no_keyword_matches(rag, add):
    add(1, "holiday")

    assert [r["document_id"] for r in rag.search("vacation")] == [1]


def test_search_with_nothing_indexed_is_empty(rag):
    assert rag.search("anything") == []


def test_same_text_in_two_documents_is_returned_once(rag, add):
    add(1, "annual leave")
    add(2, "annual leave")
    add(3, "annual bonus")

    assert sorted(r["text"] for r in rag.search("annual")) == ["annual bonus", "annual leave"]


def test_reindexing_replaces_old_chunks(rag, add):
    add(1, "old " * 600)
    add(1, "new text")

    assert texts(rag) == ["new text"]


def test_remove_deletes_only_that_document(rag, add):
    add(1, "keep")
    add(2, "drop")
    assert rag.search("drop")[0]["text"] == "drop"  # builds the keyword index first

    rag.remove(2)

    assert texts(rag) == ["keep"]
    assert [r["text"] for r in rag.search("drop")] == ["keep"]


def test_keyword_index_sees_documents_added_after_a_search(rag, add, monkeypatch):
    add(1, "first")
    rag.search("first")
    add(2, "second")
    monkeypatch.setattr(rag.store, "search", lambda question, limit: [])

    assert [r["text"] for r in rag.search("second")] == ["second"]


def test_broken_document_is_reported_and_leaves_no_chunks(rag, add):
    assert add(1, b"not a pdf", "a.pdf") is False
    assert texts(rag) == []


def test_chunks_survive_a_restart(client, rag, add):
    add(1, "annual leave")

    restarted = RagPipeline(client, FakeEmbeddingModel(), FakeRerankerModel())

    assert restarted.search("leave")[0]["text"] == "annual leave"


def test_sync_removes_orphans_and_indexes_missing_documents(rag, add, tmp_path):
    add(1, "deleted document")
    add(2, "already indexed")
    new, broken = tmp_path / "new.txt", tmp_path / "broken.pdf"
    new.write_text("missing document")
    broken.write_bytes(b"not a pdf")

    rag.sync(
        [
            (2, "a.txt", tmp_path / "gone.txt"),  # not read again
            (3, "broken.pdf", broken),
            (4, "new.txt", new),
        ]
    )

    assert texts(rag) == ["already indexed", "missing document"]
