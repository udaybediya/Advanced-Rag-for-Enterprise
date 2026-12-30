import time
from pathlib import Path

from sentence_transformers import CrossEncoder

from app.config.env import HF_TOKEN

MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
# Same folder as the embedding model
MODEL_CACHE_FOLDER = Path(__file__).resolve().parents[2] / "EM_cache"


def r_model():
    """Load the re-ranker model, downloading it on the first run."""
    try:
        start = time.time()
        MODEL_CACHE_FOLDER.mkdir(parents=True, exist_ok=True)
        reranker_model = CrossEncoder(
            MODEL_NAME, cache_folder=str(MODEL_CACHE_FOLDER), token=HF_TOKEN
        )
        print(f"Re-ranker model loaded in {time.time() - start:.2f} seconds")
        return reranker_model
    except Exception as e:
        print(f"An error occurred while loading the reranker_model: {e}")
        raise
