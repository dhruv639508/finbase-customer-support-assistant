"""One-shot ingestion script to load, clean, chunk, embed, and index all 6 PDFs."""

from __future__ import annotations

import argparse
import sys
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
    EMBEDDING_MODEL,
    PDF_CATEGORIES,
    VECTOR_STORE_DIR,
)
from app.services.chunking import chunk_documents
from app.services.document_loader import load_all_pdfs
from app.services.embeddings import embed_texts
from app.services.preprocessing import preprocess_documents
from app.services.vector_store import VectorStore


def run_ingestion(force: bool = False) -> None:
    print("=== FinBase RAG Ingestion Pipeline ===")
    print(f"Data directory : {DATA_DIR}")
    print(f"Vector store   : {VECTOR_STORE_DIR} (collection: {CHROMA_COLLECTION_NAME})")
    print(f"Chunking       : size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP}")
    print(f"Embedding model: {EMBEDDING_MODEL}")
    print()

    store = VectorStore(
        persist_dir=VECTOR_STORE_DIR,
        collection_name=CHROMA_COLLECTION_NAME,
    )

    if force:
        print("[Force mode] Resetting existing ChromaDB collection...")
        store.reset_collection()

    print("1. Loading PDFs with PyMuPDF...")
    raw_pages = load_all_pdfs(DATA_DIR, PDF_CATEGORIES)
    print(f"   Loaded {len(raw_pages)} pages across {len(PDF_CATEGORIES)} PDFs.")

    print("2. Preprocessing and cleaning text...")
    clean_pages = preprocess_documents(raw_pages)
    print(f"   Cleaned {len(clean_pages)} non-empty pages.")

    print("3. Chunking documents with RecursiveCharacterTextSplitter...")
    chunks = chunk_documents(
        clean_pages,
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    generated_counts = Counter(c["metadata"]["source"] for c in chunks)
    print(f"   Generated {len(chunks)} total chunks.")

    print("4. Generating embeddings with Sentence Transformers...")
    texts = [c["text"] for c in chunks]
    embeddings = embed_texts(texts, model_name=EMBEDDING_MODEL)
    print(f"   Generated {len(embeddings)} embeddings (dim={len(embeddings[0]) if embeddings else 0}).")

    print("5. Storing chunks in persistent ChromaDB (deduplicated)...")
    added_by_source = store.add_chunks(chunks, embeddings)
    total_counts = store.get_counts_by_source()

    print()
    print("=== Indexed Chunks Per PDF ===")
    for filename, category in PDF_CATEGORIES.items():
        gen = generated_counts.get(filename, 0)
        added = added_by_source.get(filename, 0)
        indexed = total_counts.get(filename, 0)
        print(
            f"  - {filename} ({category}): "
            f"{indexed} indexed total | {added} newly added | {gen} generated"
        )

    print(f"\nTotal chunks in ChromaDB collection '{CHROMA_COLLECTION_NAME}': {store.count()}")
    print("Ingestion complete.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest FinBase knowledge-base PDFs into ChromaDB.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reset the ChromaDB collection and re-index all PDFs from scratch.",
    )
    args = parser.parse_args()
    run_ingestion(force=args.force)


if __name__ == "__main__":
    main()
