import time
from pathlib import Path

import laya
from huggingface_hub import snapshot_download

from app.config.env import HF_TOKEN

MODEL_NAME = "convaiinnovations/laya"
# SEARCH_LIMIT in app/chat/choice.py was measured on this version, so measure again if it changes
MODEL_REVISION = "ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5"
# The repository also holds other checkpoints, which aren't needed
MODEL_FILES = ["rl_agent_config.json", "model.safetensors", "tokenizer/*", "encoder/*"]
# Same folder as the embedding model
MODEL_CACHE_FOLDER = Path(__file__).resolve().parents[2] / "EM_cache"


def c_model():
    """Load the choice model, downloading it on the first run."""
    try:
        start = time.time()
        MODEL_CACHE_FOLDER.mkdir(parents=True, exist_ok=True)
        # laya.load can't be given a cache folder, so download first and load from there
        folder = snapshot_download(
            MODEL_NAME,
            revision=MODEL_REVISION,
            cache_dir=MODEL_CACHE_FOLDER,
            allow_patterns=MODEL_FILES,
            token=HF_TOKEN,
        )
        choice_model = laya.load(folder)
        print(f"Choice model loaded in {time.time() - start:.2f} seconds")
        return choice_model
    except Exception as e:
        print(f"An error occurred while loading the choice_model: {e}")
        raise
