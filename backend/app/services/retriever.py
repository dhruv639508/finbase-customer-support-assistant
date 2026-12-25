"""Semantic retrieval layer over the persistent ChromaDB knowledge base."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from app.config import SIMILARITY_THRESHOLD, TOP_K
from app.services.embeddings import embed_query
from app.services.vector_store import VectorStore

# Matches pronouns or elliptical follow-up references that genuinely need prior turn context.
_PRONOUN_REF_RE = re.compile(
    r"\b(?:it|its|this|that|those|these|they|them|their|theirs|same|above|former|latter)\b",
    re.IGNORECASE,
)
_FOLLOW_UP_PREFIX_RE = re.compile(
    r"^(?:what about|how about|and for|and what|and how|and the|and if|also|what else|anything else|any other|is there any|are there any)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def get_vector_store() -> VectorStore:
    """Return a cached VectorStore instance backed by backend/vector_store/."""
    return VectorStore()


def is_follow_up_question(question: str) -> bool:
    """Return True only when a question relies on an earlier turn to be resolved."""
    cleaned = question.strip()
    if not cleaned:
        return False
    if _PRONOUN_REF_RE.search(cleaned):
        return True
    if _FOLLOW_UP_PREFIX_RE.search(cleaned):
        return True
    # Ultra-short fragments (<= 4 words) like "For senior citizens?" or "And the penalty?"
    if len(cleaned.split()) <= 4:
        return True
    return False


def build_retrieval_query(
    question: str,
    conversation_history: list[dict[str, str]] | None = None,
) -> str:
    """Contextualize genuine follow-up questions with the most recent user turn."""
    if not conversation_history or not is_follow_up_question(question):
        return question

    previous_user_turns = [
        msg["content"] for msg in conversation_history if msg.get("role") == "user"
    ]
    if not previous_user_turns:
        return question

    return f"{previous_user_turns[-1]} {question}"


def _chunk_dedupe_key(chunk: dict[str, Any]) -> tuple[str, int, int, str]:
    meta = chunk.get("metadata", {})
    return (
        str(meta.get("source", "")),
        int(meta.get("page", 0)),
        int(meta.get("chunk_index", -1)),
        chunk.get("text", "")[:80],
    )


def retrieve_relevant_chunks(
    question: str,
    top_k: int = TOP_K,
    similarity_threshold: float = SIMILARITY_THRESHOLD,
    category: str | None = None,
    conversation_history: list[dict[str, str]] | None = None,
    vector_store: VectorStore | None = None,
) -> list[dict[str, Any]]:
    """Retrieve top-k chunks filtered by minimum cosine similarity threshold.

    For genuine follow-up questions, merges results from both the contextualized
    query and the raw question so prior context helps resolve references without
    drowning out specific terms in the current question.
    """
    store = vector_store or get_vector_store()
    contextual_query = build_retrieval_query(question, conversation_history)

    candidates = store.query(
        query_embedding=embed_query(contextual_query),
        top_k=top_k,
        category=category,
    )

    # Also query with the raw question when contextualized so specific terms stay ranked.
    if contextual_query != question:
        raw_candidates = store.query(
            query_embedding=embed_query(question),
            top_k=top_k,
            category=category,
        )
        merged: dict[tuple[str, int, int, str], dict[str, Any]] = {}
        for chunk in candidates + raw_candidates:
            key = _chunk_dedupe_key(chunk)
            existing = merged.get(key)
            if existing is None or chunk["similarity_score"] > existing["similarity_score"]:
                merged[key] = chunk
        candidates = list(merged.values())

    filtered = [
        chunk
        for chunk in candidates
        if chunk["similarity_score"] >= similarity_threshold
    ]
    filtered.sort(key=lambda item: item["similarity_score"], reverse=True)
    return filtered[:top_k]


def format_sources(chunks: list[dict[str, Any]], snippet_max_chars: int = 240) -> list[dict[str, Any]]:
    """Build API source citation objects strictly from retrieved chunk metadata."""
    sources: list[dict[str, Any]] = []
    for chunk in chunks:
        meta = chunk.get("metadata", {})
        text = " ".join(chunk.get("text", "").split())
        snippet = text[:snippet_max_chars] + ("..." if len(text) > snippet_max_chars else "")
        sources.append(
            {
                "source": str(meta.get("source", "unknown")),
                "category": str(meta.get("category", "unknown")),
                "page": int(meta.get("page", 0)),
                "section": str(meta.get("section", "General")),
                "similarity_score": float(chunk.get("similarity_score", 0.0)),
                "snippet": snippet,
            }
        )
    return sources
