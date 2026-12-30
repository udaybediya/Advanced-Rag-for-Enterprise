RERANK_LIMIT = 3


def rerank(question, chunks, reranker_model, limit=RERANK_LIMIT):
    """Score each chunk against the question and return the best (chunk, score) pairs."""
    if not chunks:
        return []
    scores = reranker_model.predict([(question, chunk.page_content) for chunk in chunks])
    ranked = sorted(zip(chunks, scores), key=lambda pair: pair[1], reverse=True)
    return [(chunk, float(score)) for chunk, score in ranked[:limit]]
