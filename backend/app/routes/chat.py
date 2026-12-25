"""Chat API route with in-memory conversation history and strict RAG grounding."""

from __future__ import annotations

import logging
from collections import defaultdict
from threading import Lock
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.config import INSUFFICIENT_CONTEXT_MESSAGE, SIMILARITY_THRESHOLD, TOP_K
from app.schemas.chat_schema import ChatRequest, ChatResponse, SourceCitation
from app.services.embeddings import EmbeddingConfigurationError
from app.services.llm_service import LLMConfigurationError, LLMService
from app.services.retriever import format_sources, retrieve_relevant_chunks

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])

# Lightweight in-memory conversation store keyed by conversation_id
_MAX_HISTORY_MESSAGES = 12  # 6 user/assistant pairs
_conversations: dict[str, list[dict[str, str]]] = defaultdict(list)
_conversations_lock = Lock()

_llm_service = LLMService()


def _get_history(conversation_id: str) -> list[dict[str, str]]:
    with _conversations_lock:
        return list(_conversations.get(conversation_id, []))


def _append_turn(conversation_id: str, question: str, answer: str) -> None:
    with _conversations_lock:
        history = _conversations[conversation_id]
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": answer})
        if len(history) > _MAX_HISTORY_MESSAGES:
            _conversations[conversation_id] = history[-_MAX_HISTORY_MESSAGES:]


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """Answer a customer support question strictly from indexed FinBase PDFs."""
    conversation_id = request.conversation_id or str(uuid4())
    history = _get_history(conversation_id)

    try:
        chunks = retrieve_relevant_chunks(
            question=request.question,
            top_k=TOP_K,
            similarity_threshold=SIMILARITY_THRESHOLD,
            conversation_history=history,
        )
    except EmbeddingConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Retrieval failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve knowledge base context.",
        ) from exc

    if not chunks:
        _append_turn(conversation_id, request.question, INSUFFICIENT_CONTEXT_MESSAGE)
        return ChatResponse(
            answer=INSUFFICIENT_CONTEXT_MESSAGE,
            sources=[],
            grounded=False,
            conversation_id=conversation_id,
        )

    try:
        answer, is_grounded = _llm_service.generate_answer(
            question=request.question,
            context_chunks=chunks,
            conversation_history=history,
        )
    except LLMConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("LLM generation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate a response from the Gemini API.",
        ) from exc

    _append_turn(conversation_id, request.question, answer)

    citations: list[SourceCitation] = []
    if is_grounded:
        citations = [SourceCitation(**item) for item in format_sources(chunks)]

    return ChatResponse(
        answer=answer,
        sources=citations,
        grounded=is_grounded,
        conversation_id=conversation_id,
    )
