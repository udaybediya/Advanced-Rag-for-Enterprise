from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, StringConstraints

router = APIRouter()


class SearchRequest(BaseModel):
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]


class SearchResult(BaseModel):
    text: str
    document_id: int
    source: str
    page: int
    score: float  # from the re-ranker, higher is better, can be negative


@router.post("/search")
def search_documents(body: SearchRequest, request: Request) -> list[SearchResult]:
    """Return the 3 chunks that best answer the question."""
    return request.app.state.rag.search(body.question)
