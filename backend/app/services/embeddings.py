"""Lightweight embedding generation using Gemini API (google-genai).

Replaces sentence-transformers/torch so the backend runs comfortably under
512MB RAM on Render's free tier.
"""

from __future__ import annotations

import logging
import math
import re
import time
from functools import lru_cache
from typing import Sequence

from google import genai
from google.genai import types

from app.config import EMBEDDING_DIM, EMBEDDING_MODEL, GEMINI_API_KEY

logger = logging.getLogger(__name__)

_RETRY_DELAY_RE = re.compile(r"retry in (\d+(?:\.\d+)?)s", re.IGNORECASE)
_JSON_RETRY_RE = re.compile(r"retryDelay['\"]?\s*:\s*['\"]?(\d+(?:\.\d+)?)s", re.IGNORECASE)


class EmbeddingConfigurationError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or still set to a placeholder."""


@lru_cache(maxsize=1)
def get_embedding_client() -> genai.Client:
    """Return a cached google-genai Client for embedding calls."""
    api_key = GEMINI_API_KEY.strip()
    if not api_key or api_key == "YOUR_API_KEY_HERE":
        raise EmbeddingConfigurationError(
            "GEMINI_API_KEY is not configured. Please set your real Gemini API key "
            "in backend/.env (or Render environment variables)."
        )
    return genai.Client(api_key=api_key)


def _l2_normalize(vector: list[float]) -> list[float]:
    """L2-normalize a vector so cosine distance in ChromaDB is exact."""
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [v / norm for v in vector]


def _extract_retry_delay(err_msg: str, default_delay: float) -> float:
    """Extract server-suggested retry delay from a 429 error message if present."""
    match = _RETRY_DELAY_RE.search(err_msg) or _JSON_RETRY_RE.search(err_msg)
    if match:
        return float(match.group(1)) + 3.0
    return default_delay


def _embed_batch_with_retry(
    client: genai.Client,
    batch: list[str],
    model_name: str,
    task_type: str,
    output_dimensionality: int,
    max_retries: int = 8,
) -> list[list[float]]:
    """Embed a single batch with smart rate-limit backoff."""
    delay = 5.0
    for attempt in range(1, max_retries + 1):
        try:
            # Wrap each string in types.Content so gemini-embedding-2 (multimodal)
            # returns one embedding per chunk instead of fusing the list into one vector.
            contents = [
                types.Content(parts=[types.Part.from_text(text=t)])
                for t in batch
            ]
            response = client.models.embed_content(
                model=model_name,
                contents=contents,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=output_dimensionality,
                ),
            )
            vectors = [_l2_normalize(list(item.values)) for item in response.embeddings]
            if len(vectors) != len(batch):
                raise RuntimeError(
                    f"Expected {len(batch)} embeddings from {model_name}, got {len(vectors)}."
                )
            return vectors
        except Exception as exc:
            err_msg = str(exc)
            # Fail immediately if daily quota is exhausted (waiting seconds won't help).
            if "PerDay" in err_msg or "per day" in err_msg.lower():
                raise
            is_retryable = any(
                token in err_msg
                for token in (
                    "429",
                    "RESOURCE_EXHAUSTED",
                    "503",
                    "500",
                    "UNAVAILABLE",
                    "DEADLINE_EXCEEDED",
                )
            )
            if not is_retryable or attempt == max_retries:
                raise
            wait_seconds = _extract_retry_delay(err_msg, delay)
            logger.warning(
                "Embedding batch failed (attempt %d/%d) — waiting %.1fs before retry...",
                attempt,
                max_retries,
                wait_seconds,
            )
            print(
                f"   [Rate limit] Waiting {wait_seconds:.1f}s before retrying batch (attempt {attempt}/{max_retries})...",
                flush=True,
            )
            time.sleep(wait_seconds)
            delay = min(max(delay * 2.0, wait_seconds), 65.0)
    return []


def embed_texts(
    texts: Sequence[str],
    model_name: str = EMBEDDING_MODEL,
    batch_size: int = 90,
    output_dimensionality: int = EMBEDDING_DIM,
    inter_batch_delay: float = 0.0,
) -> list[list[float]]:
    """Generate L2-normalized document embeddings via Gemini API."""
    if not texts:
        return []

    client = get_embedding_client()
    all_vectors: list[list[float]] = []
    text_list = list(texts)
    total = len(text_list)

    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        batch = text_list[start:end]
        vectors = _embed_batch_with_retry(
            client=client,
            batch=batch,
            model_name=model_name,
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=output_dimensionality,
        )
        all_vectors.extend(vectors)
        if end < total and inter_batch_delay > 0:
            time.sleep(inter_batch_delay)

    return all_vectors


def embed_query(
    query: str,
    model_name: str = EMBEDDING_MODEL,
    output_dimensionality: int = EMBEDDING_DIM,
) -> list[float]:
    """Generate a single L2-normalized query embedding via Gemini API."""
    client = get_embedding_client()
    vectors = _embed_batch_with_retry(
        client=client,
        batch=[query],
        model_name=model_name,
        task_type="RETRIEVAL_QUERY",
        output_dimensionality=output_dimensionality,
    )
    return vectors[0]
