from contextlib import asynccontextmanager, closing

import uvicorn
from fastapi import FastAPI

from app.api import chat, documents, search, users
from app.chat.chat_pipeline import ChatPipeline
from app.config.db import getDB
from app.config.main_db import getMainDB
from app.config.tables import createTables
from app.config.uploads import getUploadPath
from app.model.choice_model import c_model
from app.model.embedding_model import e_model
from app.model.main_model import m_model
from app.model.reranker_model import r_model
from app.rag.rag_pipeline import RagPipeline


def storedDocuments():
    """Return the (id, name, path) of every uploaded document."""
    with closing(getMainDB()) as db:
        rows = db.execute("SELECT id, name, path FROM documents ORDER BY id").fetchall()
    return [(row["id"], row["name"], getUploadPath(row["path"])) for row in rows]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the backend starts
    createTables()
    app.state.chroma_client = getDB()
    # Models load once here. The rest of the project uses them from app.state
    app.state.embedding_model = e_model()
    app.state.reranker_model = r_model()
    app.state.choice_model = c_model()
    app.state.rag = RagPipeline(
        app.state.chroma_client, app.state.embedding_model, app.state.reranker_model
    )
    app.state.rag.sync(storedDocuments())
    app.state.chat = ChatPipeline(app.state.choice_model, app.state.rag, m_model())
    yield


app = FastAPI(title="Enterprise RAG", lifespan=lifespan)
app.include_router(users.router)
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(chat.router)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
