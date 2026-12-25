"""One-shot (and resumable) ingestion script using Gemini embeddings and ChromaDB."""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

# Ensure backend/ is importable when executed directly
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import (
    CHROMA_COLLECTION_NAME,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DATA_DIR,
    EMBEDDING_DIM,
    EMBEDDING_MODEL,
    PDF_CATEGORIES,
    VECTOR_STORE_DIR,
)
from app.services.chunking import chunk_documents
from app.services.document_loader import load_all_pdfs
from app.services.embeddings import embed_texts
from app.services.preprocessing import preprocess_documents
from app.services.vector_store import VectorStore, make_chunk_id


def run_ingestion(force: bool = False, batch_size: int = 90) -> None:
    print("=== FinBase RAG Ingestion Pipeline ===", flush=True)
    print(f"Data directory : {DATA_DIR}", flush=True)
    print(f"Vector store   : {VECTOR_STORE_DIR} (collection: {CHROMA_COLLECTION_NAME})", flush=True)
    print(f"Chunking       : size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP}", flush=True)
    print(f"Embedding model: {EMBEDDING_MODEL} (dim={EMBEDDING_DIM})", flush=True)
    print(flush=True)

    store = VectorStore(
        persist_dir=VECTOR_STORE_DIR,
        collection_name=CHROMA_COLLECTION_NAME,
    )

    if force:
        print("[Force mode] Resetting existing ChromaDB collection...", flush=True)
        store.reset_collection()

    print("1. Loading PDFs with PyMuPDF...", flush=True)
    raw_pages = load_all_pdfs(DATA_DIR, PDF_CATEGORIES)
    print(f"   Loaded {len(raw_pages)} pages across {len(PDF_CATEGORIES)} PDFs.", flush=True)

    print("2. Preprocessing and cleaning text...", flush=True)
    clean_pages = preprocess_documents(raw_pages)
    print(f"   Cleaned {len(clean_pages)} non-empty pages.", flush=True)

    print("3. Chunking documents with RecursiveCharacterTextSplitter...", flush=True)
    chunks = chunk_documents(
        clean_pages,
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    generated_counts = Counter(c["metadata"]["source"] for c in chunks)
    print(f"   Generated {len(chunks)} total chunks.", flush=True)

    # Filter out chunks already indexed in ChromaDB so we never waste API quota.
    existing_ids = set(store.collection.get(include=[]).get("ids") or [])
    pending_chunks = []
    seen_ids = set(existing_ids)
    for chunk in chunks:
        meta = chunk["metadata"]
        cid = make_chunk_id(
            str(meta["source"]),
            int(meta["page"]),
            int(meta["chunk_index"]),
            chunk["text"],
        )
        if cid not in seen_ids:
            seen_ids.add(cid)
            pending_chunks.append(chunk)

    print(
        f"4. Embedding & indexing {len(pending_chunks)} pending chunks "
        f"({len(existing_ids)} already indexed)...",
        flush=True,
    )

    added_by_source: Counter[str] = Counter()
    total_pending = len(pending_chunks)
    total_batches = (total_pending + batch_size - 1) // batch_size if total_pending else 0

    for batch_num, start in enumerate(range(0, total_pending, batch_size), start=1):
        end = min(start + batch_size, total_pending)
        batch_chunks = pending_chunks[start:end]
        batch_texts = [c["text"] for c in batch_chunks]

        print(
            f"   [Batch {batch_num}/{total_batches}] Embedding chunks {start + 1}..{end}...",
            flush=True,
        )
        batch_embeddings = embed_texts(
            batch_texts,
            model_name=EMBEDDING_MODEL,
            batch_size=len(batch_texts),
            output_dimensionality=EMBEDDING_DIM,
        )
        batch_added = store.add_chunks(batch_chunks, batch_embeddings)
        added_by_source.update(batch_added)
        print(
            f"   [Batch {batch_num}/{total_batches}] Stored. Total in ChromaDB: {store.count()}",
            flush=True,
        )

        # Stay comfortably under Gemini free-tier limit (100 embed requests/min).
        if end < total_pending:
            print("   Sleeping 62s to respect Gemini free-tier RPM quota...", flush=True)
            time.sleep(62)

    total_counts = store.get_counts_by_source()

    print(flush=True)
    print("=== Indexed Chunks Per PDF ===", flush=True)
    for filename, category in PDF_CATEGORIES.items():
        gen = generated_counts.get(filename, 0)
        added = added_by_source.get(filename, 0)
        indexed = total_counts.get(filename, 0)
        print(
            f"  - {filename} ({category}): "
            f"{indexed} indexed total | {added} newly added | {gen} generated",
            flush=True,
        )

    print(f"\nTotal chunks in ChromaDB collection '{CHROMA_COLLECTION_NAME}': {store.count()}", flush=True)
    print("Ingestion complete.", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest FinBase knowledge-base PDFs into ChromaDB.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reset the ChromaDB collection and re-index all PDFs from scratch.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=90,
        help="Number of chunks per embedding batch (default 90 for free-tier 100 RPM).",
    )
    args = parser.parse_args()
    run_ingestion(force=args.force, batch_size=args.batch_size)


if __name__ == "__main__":
    main()
