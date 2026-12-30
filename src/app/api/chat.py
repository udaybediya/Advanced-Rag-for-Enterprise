from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from app.chat.chat_pipeline import isFull
from app.model.main_model import MainModelError

router = APIRouter()


class Turn(BaseModel):
    question: str
    answer: str


class ChatRequest(BaseModel):
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]
    history: list[Turn] = []  # the chat so far, kept by the browser and never saved here


class Source(BaseModel):
    document_id: int
    source: str
    page: int


class ChatReply(BaseModel):
    answer: str
    used_rag: bool
    sources: list[Source]  # the excerpts given to the main model, empty without RAG
    chat_full: bool  # the user has to start a new chat


@router.post("/chat")
def chat(body: ChatRequest, request: Request) -> ChatReply:
    """Answer one message, searching the documents first if it needs them."""
    history = [turn.model_dump() for turn in body.history]
    if isFull(history):
        raise HTTPException(413, "This chat has reached its limit. Please start a new chat.")
    try:
        return request.app.state.chat.reply(body.message, history)
    except MainModelError as e:
        raise HTTPException(e.status, str(e)) from e
