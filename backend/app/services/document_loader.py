"""PDF loading service using PyMuPDF (fitz) with table-aware extraction."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf as fitz  # PyMuPDF

from app.config import DATA_DIR, PDF_CATEGORIES


def _rects_overlap(a: fitz.Rect, b: fitz.Rect, threshold: float = 0.5) -> bool:
    """Return True if a significant fraction of block rect `a` lies inside table rect `b`."""
    intersection = a & b
    if intersection.is_empty:
        return False
    a_area = max(a.get_area(), 1e-6)
    return (intersection.get_area() / a_area) >= threshold


def _table_to_markdown(table_rows: list[list[str | None]]) -> str:
    """Convert extracted PDF table rows into compact pipe-delimited rows."""
    cleaned_rows: list[list[str]] = []
    for row in table_rows:
        cells = [" ".join((cell or "").split()) for cell in row]
        if any(cells):
            cleaned_rows.append(cells)

    if not cleaned_rows:
        return ""

    lines = [" | ".join(cleaned_rows[0])]
    if len(cleaned_rows) > 1:
        lines.append(" | ".join("---" for _ in cleaned_rows[0]))
        for row in cleaned_rows[1:]:
            lines.append(" | ".join(row))
    return "\n".join(lines)


def _extract_page_text_with_tables(page: fitz.Page) -> str:
    """Extract page text in reading order while formatting tables as pipe rows."""
    try:
        finder = page.find_tables()
        tables = list(finder.tables) if finder else []
    except Exception:
        tables = []

    if not tables:
        return page.get_text("text")

    table_entries: list[tuple[float, float, fitz.Rect, str]] = []
    for tbl in tables:
        try:
            bbox = fitz.Rect(tbl.bbox)
            rows = tbl.extract()
            md = _table_to_markdown(rows)
            if md:
                table_entries.append((bbox.y0, bbox.x0, bbox, md))
        except Exception:
            continue

    if not table_entries:
        return page.get_text("text")

    table_rects = [entry[2] for entry in table_entries]
    items: list[tuple[float, float, str]] = [
        (y0, x0, md) for y0, x0, _, md in table_entries
    ]

    # Collect non-table text blocks so table content is not duplicated.
    for block in page.get_text("blocks"):
        if len(block) < 7 or block[6] != 0:  # 0 = text block
            continue
        bx0, by0, bx1, by1, btext = block[0], block[1], block[2], block[3], block[4]
        brect = fitz.Rect(bx0, by0, bx1, by1)
        if any(_rects_overlap(brect, trect) for trect in table_rects):
            continue
        cleaned = (btext or "").strip()
        if cleaned:
            items.append((by0, bx0, cleaned))

    items.sort(key=lambda item: (round(item[0], 1), round(item[1], 1)))
    return "\n\n".join(item[2] for item in items)


def load_pdf(pdf_path: Path, category: str) -> list[dict[str, Any]]:
    """Extract text page-by-page from a single PDF while preserving metadata."""
    documents: list[dict[str, Any]] = []
    source_name = pdf_path.name

    with fitz.open(pdf_path) as doc:
        for page_idx, page in enumerate(doc, start=1):
            raw_text = _extract_page_text_with_tables(page)
            if not raw_text or not raw_text.strip():
                continue
            documents.append(
                {
                    "text": raw_text,
                    "metadata": {
                        "source": source_name,
                        "page": page_idx,
                        "category": category,
                    },
                }
            )

    return documents


def load_all_pdfs(
    data_dir: Path | str = DATA_DIR,
    pdf_categories: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Load all configured knowledge-base PDFs from backend/data/."""
    directory = Path(data_dir)
    mapping = pdf_categories or PDF_CATEGORIES
    all_pages: list[dict[str, Any]] = []

    for filename, category in mapping.items():
        pdf_path = directory / filename
        if not pdf_path.exists():
            raise FileNotFoundError(f"Expected PDF not found: {pdf_path}")
        all_pages.extend(load_pdf(pdf_path, category))

    return all_pages
