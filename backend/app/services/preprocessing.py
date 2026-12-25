"""Text cleaning and normalization preserving financial details and structure."""

from __future__ import annotations

import re

# Matches PDF headings like "Section 1: ...", "1.2 FinBase Luxe...", or table headers
_HEADING_RE = re.compile(
    r"^(?:Section\s+\d+\s*:|\d+\.\d+(?:\.\d+)?\s+[A-Z]|Table of Contents$)"
)
_BULLET_OR_LIST_RE = re.compile(r"^(?:[•\-\*]|\d+\.)\s+")
_TABLE_ROW_RE = re.compile(r"\|")
_METADATA_LINE_RE = re.compile(
    r"^(?:Document Code|Effective Date|Issuing Authority|Classification):"
)
_TOC_LINK_RE = re.compile(r"\[([^\]]+)\]\(#[^)]+\)")


def normalize_currency_and_artifacts(text: str) -> str:
    """Restore missing Rupee glyphs (■ / PyMuPDF 'I' -> ₹) and remove PDF markdown noise."""
    # In the source PDFs, ReportLab/Helvetica renders ₹ as solid black square ■ (U+25A0)
    # visually and decodes as ASCII 'I' before numeric amounts via PyMuPDF
    # (e.g., I1,000, I40,000, I1.5L/mo, I999).
    text = re.sub(r"[■\uf0a7\u25a0](?=\s?\d)", "₹", text)
    text = re.sub(r"(?<![A-Za-z0-9])I(?=\d)", "₹", text)
    # Normalize non-breaking spaces and CRLF line endings.
    text = text.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")
    # Convert literal markdown links in Table of Contents like [Section 1: ...](#section-1)
    text = _TOC_LINK_RE.sub(r"\1", text)
    # Strip literal markdown bold markers like **0.50% p.a.** without altering numbers/symbols.
    text = text.replace("**", "")
    # Remove trailing stray backticks around emails while keeping email text intact.
    text = re.sub(r"`([^`]+)`", r"\1", text)
    # Normalize spaces inside ₹ amounts (e.g. "₹ 1,000" -> "₹1,000")
    text = re.sub(r"₹\s+(?=\d)", "₹", text)
    return text


def _is_structural_line(line: str) -> bool:
    """Return True if a line should stay on its own line (heading, bullet, table, metadata)."""
    return bool(
        _HEADING_RE.match(line)
        or _BULLET_OR_LIST_RE.match(line)
        or _TABLE_ROW_RE.search(line)
        or _METADATA_LINE_RE.match(line)
    )


def _should_join_lines(prev_line: str, curr_line: str) -> bool:
    """Decide whether a hard PDF line break broke a sentence/bullet mid-thought."""
    if not prev_line or not curr_line:
        return False
    if _TABLE_ROW_RE.search(prev_line) or _TABLE_ROW_RE.search(curr_line):
        return False
    if _is_structural_line(curr_line):
        return False
    if _HEADING_RE.match(prev_line) or _METADATA_LINE_RE.match(prev_line):
        return False
    # If previous line ended with sentence punctuation, start a fresh line.
    if prev_line.endswith((".", "!", "?", ":", ";")):
        return False
    # Otherwise, likely wrapped mid-sentence by PDF column width.
    return True


def clean_text(raw_text: str) -> str:
    """Clean extra whitespace and broken line breaks while preserving financial facts.

    Preserves:
    - Headings (Section N: ..., X.Y ...)
    - Financial values (₹, %, GST, timelines like T+2, 24 hours, 45 to 50 days)
    - Table rows delimited with '|'
    - Bullet points and numbered list items
    """
    text = normalize_currency_and_artifacts(raw_text)
    raw_lines = text.split("\n")

    merged_lines: list[str] = []
    for raw_line in raw_lines:
        line = re.sub(r"[ \t]{2,}", " ", raw_line).strip()
        if not line:
            if merged_lines and merged_lines[-1] != "":
                merged_lines.append("")
            continue

        if merged_lines and merged_lines[-1] != "" and _should_join_lines(merged_lines[-1], line):
            # Rejoin hyphenated line breaks cleanly only when clearly split across lines
            if merged_lines[-1].endswith("-") and line[0].islower():
                merged_lines[-1] = merged_lines[-1][:-1] + line
            else:
                merged_lines[-1] = f"{merged_lines[-1]} {line}"
        else:
            merged_lines.append(line)

    cleaned = "\n".join(merged_lines)
    # Collapse 3+ consecutive newlines down to 2.
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def preprocess_documents(documents: list[dict]) -> list[dict]:
    """Clean text across all loaded page documents while preserving metadata."""
    processed: list[dict] = []
    for doc in documents:
        cleaned = clean_text(doc.get("text", ""))
        if not cleaned:
            continue
        processed.append(
            {
                "text": cleaned,
                "metadata": dict(doc.get("metadata", {})),
            }
        )
    return processed
