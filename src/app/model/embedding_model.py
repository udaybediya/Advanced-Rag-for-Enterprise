import os
from pathlib import Path
from sentence_transformers import SentenceTransformer
from app.config.env import HF_TOKEN
import time

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_CACHE_FOLDER = Path(__file__).resolve().parents[2] / "EM_cache"


def e_model():

    try:
        start = time.time()
        # Create cache folder if it doesn't exist
        os.makedirs(MODEL_CACHE_FOLDER, exist_ok=True)

        # Load model or download it if not cached
        embedding_model = SentenceTransformer(
            MODEL_NAME, cache_folder=MODEL_CACHE_FOLDER, token=HF_TOKEN
        )

        print("Embedding model loaded successfully!")

        end = time.time()
        
        print(f"Time taken to load the embedding model: {end - start:.2f} seconds")
        return embedding_model

    except Exception as e:
        print(f"An error occurred while loading the embedding_model: {e}")
        raise
