from langchain_core.documents import Document

COLLECTION_NAME = "document_chunks"


class VectorStore:
    """The chunks saved in RagDB. All reads and writes of RagDB go through here."""

    def __init__(self, client, embedding_model):
        self.model = embedding_model
        self.batch_size = client.get_max_batch_size()
        self.collection = client.get_or_create_collection(
            COLLECTION_NAME,
            embedding_function=None,  # the shared embedding model is used instead
            configuration={"hnsw": {"space": "cosine"}},
        )
        self.version = 0  # goes up on every change, so the keyword index knows it is old

    def embed(self, texts):
        return self.model.encode(texts, show_progress_bar=False)

    def saveDocument(self, document_id, chunks):
        """Save a document's chunks in place of any it had before."""
        texts = [chunk.page_content for chunk in chunks]
        embeddings = self.embed(texts)  # first, so a failure here keeps the old chunks
        self.deleteDocument(document_id)
        try:
            for start in range(0, len(chunks), self.batch_size):
                end = min(start + self.batch_size, len(chunks))
                self.collection.add(
                    ids=[f"{document_id}-{number}" for number in range(start, end)],
                    documents=texts[start:end],
                    embeddings=embeddings[start:end],
                    metadatas=[chunk.metadata for chunk in chunks[start:end]],
                )
        except Exception:
            self.deleteDocument(document_id)  # never keep half a document
            raise
        finally:
            self.version += 1

    def deleteDocument(self, document_id):
        self.collection.delete(where={"document_id": document_id})
        self.version += 1

    def documentIds(self):
        rows = self.collection.get(include=["metadatas"])["metadatas"]
        return {row["document_id"] for row in rows}

    def allChunks(self):
        rows = self.collection.get(include=["documents", "metadatas"])
        return self.toChunks(rows["ids"], rows["documents"], rows["metadatas"])

    def search(self, question, limit):
        """Return the chunks closest in meaning to the question, best first."""
        rows = self.collection.query(
            query_embeddings=self.embed([question]),
            n_results=limit,
            include=["documents", "metadatas"],
        )
        return self.toChunks(rows["ids"][0], rows["documents"][0], rows["metadatas"][0])

    @staticmethod
    def toChunks(ids, texts, metadatas):
        return [
            Document(id=id, page_content=text, metadata=metadata)
            for id, text, metadata in zip(ids, texts, metadatas)
        ]
