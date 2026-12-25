"""Gemini LLM generation service with strict RAG grounding and conversation history."""

from __future__ import annotations

from typing import Any

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL, INSUFFICIENT_CONTEXT_MESSAGE

SYSTEM_INSTRUCTION = f"""You are the official FinBase Customer Support Assistant.
Follow these strict rules without exception:

1. STRICT GROUNDING: Answer ONLY using facts explicitly present in the provided "Retrieved Context" section. Do NOT use outside knowledge, assumptions, or general banking rules.
2. NO HALLUCINATION: Never invent, estimate, or alter financial numbers, interest rates, fees, GST rates, timelines, eligibility thresholds, penalties, limits, or policy conditions.
3. PRESERVE PRECISION: Copy exact figures (including ₹ amounts, percentages, GST, day/month/year timelines), conditions, caps, and exclusions verbatim from the context.
4. INSUFFICIENT CONTEXT: If the Retrieved Context does not contain enough information to answer the user's question accurately, respond with ONLY this exact message:
"{INSUFFICIENT_CONTEXT_MESSAGE}"
5. MULTI-TURN FOLLOW-UPS: Use conversation history ONLY to resolve what the user is referring to (such as "it", "that card", "senior citizens"), and still verify every single factual claim against the Retrieved Context.
6. STYLE & CITATIONS: Be concise, helpful, clear, and well-structured (use short bullet points when listing fees, limits, or eligibility rules). Do NOT fabricate document names, page numbers, or URLs—the system attaches verified sources separately.
"""


class LLMConfigurationError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or still set to a placeholder."""


class LLMService:
    """Handles grounded response generation via the official google-genai SDK."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str = GEMINI_MODEL,
    ) -> None:
        self.api_key = (api_key if api_key is not None else GEMINI_API_KEY).strip()
        self.model_name = model_name
        self._client: genai.Client | None = None

    def _get_client(self) -> genai.Client:
        if not self.api_key or self.api_key == "YOUR_API_KEY_HERE":
            raise LLMConfigurationError(
                "GEMINI_API_KEY is not configured. Please set your real Gemini API key "
                "in backend/.env and restart the server."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    @staticmethod
    def _format_context(chunks: list[dict[str, Any]]) -> str:
        blocks: list[str] = []
        for idx, chunk in enumerate(chunks, start=1):
            meta = chunk.get("metadata", {})
            header = (
                f"[Context {idx} | Source: {meta.get('source', 'unknown')} | "
                f"Category: {meta.get('category', 'unknown')} | "
                f"Page: {meta.get('page', '?')} | "
                f"Section: {meta.get('section', 'General')}]"
            )
            blocks.append(f"{header}\n{chunk.get('text', '').strip()}")
        return "\n\n---\n\n".join(blocks)

    @staticmethod
    def _build_contents(
        question: str,
        context_chunks: list[dict[str, Any]],
        conversation_history: list[dict[str, str]] | None = None,
        max_history_turns: int = 6,
    ) -> list[types.Content]:
        contents: list[types.Content] = []

        # Include recent prior turns for follow-up continuity
        if conversation_history:
            trimmed = conversation_history[-(max_history_turns * 2) :]
            for msg in trimmed:
                role = "model" if msg.get("role") == "assistant" else "user"
                text = (msg.get("content") or "").strip()
                if text:
                    contents.append(
                        types.Content(
                            role=role,
                            parts=[types.Part.from_text(text=text)],
                        )
                    )

        context_block = LLMService._format_context(context_chunks)
        user_prompt = (
            f"Retrieved Context:\n{context_block}\n\n"
            f"Customer Question:\n{question}\n\n"
            "Provide a strictly grounded answer using only the Retrieved Context above."
        )
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_prompt)],
            )
        )
        return contents

    @staticmethod
    def is_insufficient_context_response(answer: str) -> bool:
        """Detect whether the model returned the insufficient-context refusal."""
        normalized = " ".join(answer.lower().split())
        refusal_markers = (
            "couldn't find enough information in the finbase knowledge base",
            "could not find enough information in the finbase knowledge base",
            "do not have enough information in the finbase knowledge base",
            "not mentioned in the provided context",
            "not found in the provided context",
        )
        return any(marker in normalized for marker in refusal_markers)

    def generate_answer(
        self,
        question: str,
        context_chunks: list[dict[str, Any]],
        conversation_history: list[dict[str, str]] | None = None,
    ) -> tuple[str, bool]:
        """Generate a strictly grounded answer.

        Returns (answer_text, is_grounded).
        """
        if not context_chunks:
            return INSUFFICIENT_CONTEXT_MESSAGE, False

        client = self._get_client()
        contents = self._build_contents(
            question=question,
            context_chunks=context_chunks,
            conversation_history=conversation_history,
        )

        response = client.models.generate_content(
            model=self.model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.0,
                max_output_tokens=1024,
            ),
        )

        answer = (response.text or "").strip()
        if not answer or self.is_insufficient_context_response(answer):
            return INSUFFICIENT_CONTEXT_MESSAGE, False

        return answer, True
