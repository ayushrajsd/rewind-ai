from __future__ import annotations
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
from src.config import EMBEDDING_MODEL

_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        print(f"Loading embedding model '{EMBEDDING_MODEL}' (downloads on first run)...")
        _model = SentenceTransformer(EMBEDDING_MODEL)
        print("Embedding model ready.")
    return _model


def embed_texts(texts: List[str]) -> np.ndarray:
    """Return L2-normalised float32 embeddings for a list of texts."""
    model = get_model()
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return embeddings.astype(np.float32)


def embed_query(query: str) -> np.ndarray:
    return embed_texts([query])[0]
