from app.rag.loader import readPages
from app.rag.reranker import rerank
from app.rag.retriever import HybridRetriever
from app.rag.splitter import splitPages
from app.rag.vector_store import VectorStore


class RagPipeline:
    """Connects the RAG steps. Created once at startup and shared as app.state.rag."""

    def __init__(self, chroma_client, embedding_model, reranker_model):
        self.store = VectorStore(chroma_client, embedding_model)
        self.retriever = HybridRetriever(self.store)
        self.reranker_model = reranker_model

    def index(self, document_id, name, path):
        """Read, split and save one document. Returns False if that isn't possible."""
        try:
            chunks = splitPages(readPages(path), document_id, name)
            self.store.saveDocument(document_id, chunks)
            print(f"Indexed {name}: {len(chunks)} chunks")
            return True
        except Exception as e:
            print(f"Could not index {name}: {e}")
            return False

    def remove(self, document_id):
        self.store.deleteDocument(document_id)

    def search(self, question):
        """Retrieve 10 chunks, re-rank them and return the best 3."""
        chunks = self.retriever.retrieve(question)
        return [
            {"text": chunk.page_content, **chunk.metadata, "score": score}
            for chunk, score in rerank(question, chunks, self.reranker_model)
        ]

    def sync(self, documents):
        """Make RagDB match the documents table, given as (id, name, path) rows."""
        indexed = self.store.documentIds()
        for document_id in indexed - {row[0] for row in documents}:
            self.remove(document_id)
        for document_id, name, path in documents:
            if document_id not in indexed:
                self.index(document_id, name, path)
