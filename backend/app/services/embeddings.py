"""Embedding generation service using Sentence Transformers."""

from __future__ import annotations

from functools import lru_cache
from typing import Sequence

from sentence_transformers import SentenceTransformer

from app.config import EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_embedding_model(model_name: str = EMBEDDING_MODEL) -> SentenceTransformer:
    """Load and cache the SentenceTransformer model (default: all-MiniLM-L6-v2)."""
    return SentenceTransformer(model_name)


def embed_texts(
    texts: Sequence[str],
    model_name: str = EMBEDDING_MODEL,
    batch_size: int = 32,
) -> list[list[float]]:
    """Generate normalized dense vector embeddings for a batch of texts."""
    if not texts:
        return []
    model = get_embedding_model(model_name)
    vectors = model.encode(
        list(texts),
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=True,
    )
    return vectors.tolist()


def embed_query(query: str, model_name: str = EMBEDDING_MODEL) -> list[float]:
    """Generate a normalized dense vector embedding for a single query string."""
    embeddings = embed_texts([query], model_name=model_name, batch_size=1)
    return embeddings[0]
