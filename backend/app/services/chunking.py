"""Chunking service using RecursiveCharacterTextSplitter with section tracking."""

from __future__ import annotations

import re
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import CHUNK_OVERLAP, CHUNK_SIZE

_SECTION_HEADER_RE = re.compile(r"^(Section\s+\d+\s*:[^\n]+)", re.MULTILINE)
_SUBSECTION_HEADER_RE = re.compile(r"^(\d+\.\d+\s+[A-Z][^\n]+)", re.MULTILINE)


def _split_page_by_sections(
    text: str,
    starting_section: str = "General",
) -> tuple[list[tuple[str, str]], str]:
    """Split a cleaned page into (section_name, section_text) segments.

    Carries forward the last active section heading across page boundaries.
    """
    lines = text.split("\n")
    segments: list[tuple[str, list[str]]] = []
    current_section = starting_section
    buffer: list[str] = []

    for line in lines:
        stripped = line.strip()
        # Ignore TOC bullet lines when updating active section tracking
        if stripped.startswith(("•", "-", "*")):
            buffer.append(line)
            continue

        sec_match = _SECTION_HEADER_RE.match(stripped)
        if sec_match:
            if any(part.strip() for part in buffer):
                segments.append((current_section, buffer))
                buffer = []
            current_section = sec_match.group(1).strip()
            buffer.append(line)
            continue

        buffer.append(line)

    if any(part.strip() for part in buffer):
        segments.append((current_section, buffer))

    result = [(sec, "\n".join(lines_buf).strip()) for sec, lines_buf in segments]
    return result, current_section


def _detect_subsection_label(chunk_text: str, parent_section: str) -> str:
    """Keep the parent section label, refining with subsection when it starts the chunk."""
    first_line = chunk_text.strip().split("\n", 1)[0].strip()
    if _SUBSECTION_HEADER_RE.match(first_line) and parent_section == "General":
        return first_line
    return parent_section


def chunk_documents(
    documents: list[dict[str, Any]],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    """Split preprocessed page documents into overlapping chunks with metadata.

    Preserves metadata: source, category, page, section, chunk_index.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "; ", " ", ""],
        length_function=len,
    )

    all_chunks: list[dict[str, Any]] = []
    active_section_by_source: dict[str, str] = {}
    chunk_counter_by_source: dict[str, int] = {}

    for doc in documents:
        meta = doc.get("metadata", {})
        source = str(meta.get("source", "unknown"))
        category = str(meta.get("category", "unknown"))
        page = int(meta.get("page", 0))
        text = doc.get("text", "")

        starting_section = active_section_by_source.get(source, "General")
        section_segments, last_section = _split_page_by_sections(text, starting_section)
        active_section_by_source[source] = last_section

        for section_name, section_text in section_segments:
            if not section_text:
                continue
            pieces = splitter.split_text(section_text)
            for piece in pieces:
                cleaned_piece = piece.strip()
                if len(cleaned_piece) < 20:
                    continue

                chunk_index = chunk_counter_by_source.get(source, 0)
                chunk_counter_by_source[source] = chunk_index + 1

                resolved_section = _detect_subsection_label(cleaned_piece, section_name)
                all_chunks.append(
                    {
                        "text": cleaned_piece,
                        "metadata": {
                            "source": source,
                            "category": category,
                            "page": page,
                            "section": resolved_section,
                            "chunk_index": chunk_index,
                        },
                    }
                )

    return all_chunks
