from pathlib import Path
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

DB_FOLDER = Path(__file__).resolve().parents[2] / "RagDB"


def getDB():
    try:
        DB_FOLDER.mkdir(parents=True, exist_ok=True)
        return chromadb.PersistentClient(path=str(DB_FOLDER))
    except Exception as e:
        print(f"An error occurred while initializing the database: {e}")
        raise
