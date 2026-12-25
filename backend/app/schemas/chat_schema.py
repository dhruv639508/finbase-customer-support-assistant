"""Pydantic schemas for the FinBase Customer Support Assistant API."""

from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """Incoming payload for POST /api/chat."""

    question: str = Field(..., min_length=1, max_length=2000, description="User question")
    conversation_id: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Optional conversation ID for multi-turn follow-up questions",
    )

    @field_validator("question")
    @classmethod
    def strip_and_validate_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty or whitespace only.")
        return cleaned


class SourceCitation(BaseModel):
    """Metadata citation derived strictly from an actually retrieved ChromaDB chunk."""

    source: str
    category: str
    page: int
    section: str
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    snippet: str = Field(..., description="Short excerpt from the retrieved chunk")


class ChatResponse(BaseModel):
    """Response payload for POST /api/chat."""

    answer: str
    sources: list[SourceCitation] = Field(default_factory=list)
    grounded: bool
    conversation_id: Optional[str] = None
