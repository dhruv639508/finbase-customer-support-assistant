"""Persistent ChromaDB vector store management."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection

from app.config import CHROMA_COLLECTION_NAME, VECTOR_STORE_DIR


def make_chunk_id(source: str, page: int, chunk_index: int, content: str) -> str:
    """Build a deterministic ID for a chunk to prevent duplicate indexing."""
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]
    stem = Path(source).stem
    return f"{stem}_p{page}_c{chunk_index}_{content_hash}"


class VectorStore:
    """Wrapper around persistent ChromaDB using cosine similarity."""

    def __init__(
        self,
        persist_dir: Path | str = VECTOR_STORE_DIR,
        collection_name: str = CHROMA_COLLECTION_NAME,
    ) -> None:
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection: Collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def reset_collection(self) -> None:
        """Delete and recreate the collection (used for forced full re-ingestion)."""
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        """Return total number of vectors currently indexed."""
        return self.collection.count()

    def get_source_ids(self, source: str) -> set[str]:
        """Return existing chunk IDs stored for a given PDF source filename."""
        result = self.collection.get(where={"source": source}, include=[])
        return set(result.get("ids") or [])

    def get_counts_by_source(self) -> dict[str, int]:
        """Return total indexed chunk counts grouped by PDF source filename."""
        result = self.collection.get(include=["metadatas"])
        counts: dict[str, int] = {}
        for meta in result.get("metadatas") or []:
            if not meta:
                continue
            src = str(meta.get("source", "unknown"))
            counts[src] = counts.get(src, 0) + 1
        return dict(sorted(counts.items()))

    def add_chunks(
        self,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
        batch_size: int = 100,
    ) -> dict[str, int]:
        """Insert chunks into ChromaDB using deterministic IDs, skipping duplicates.

        Returns a dict mapping source filename -> number of newly added chunks.
        """
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length.")

        added_by_source: dict[str, int] = {}
        existing_ids_cache: dict[str, set[str]] = {}

        new_ids: list[str] = []
        new_docs: list[str] = []
        new_metas: list[dict[str, Any]] = []
        new_embs: list[list[float]] = []

        for chunk, embedding in zip(chunks, embeddings):
            meta = chunk["metadata"]
            source = str(meta["source"])
            page = int(meta["page"])
            chunk_index = int(meta["chunk_index"])
            text = chunk["text"]

            if source not in existing_ids_cache:
                existing_ids_cache[source] = self.get_source_ids(source)

            chunk_id = make_chunk_id(source, page, chunk_index, text)
            if chunk_id in existing_ids_cache[source]:
                continue

            # Guard against duplicate IDs within the same batch
            existing_ids_cache[source].add(chunk_id)

            new_ids.append(chunk_id)
            new_docs.append(text)
            new_metas.append(
                {
                    "source": source,
                    "category": str(meta["category"]),
                    "page": page,
                    "section": str(meta.get("section", "General")),
                    "chunk_index": chunk_index,
                }
            )
            new_embs.append(embedding)
            added_by_source[source] = added_by_source.get(source, 0) + 1

        for start in range(0, len(new_ids), batch_size):
            end = start + batch_size
            self.collection.upsert(
                ids=new_ids[start:end],
                documents=new_docs[start:end],
                metadatas=new_metas[start:end],
                embeddings=new_embs[start:end],
            )

        return added_by_source

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 4,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        """Query the collection and return candidate chunks with cosine similarity."""
        if self.count() == 0:
            return []

        where_filter = {"category": category} if category else None
        raw = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.count()),
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        distances = (raw.get("distances") or [[]])[0]

        results: list[dict[str, Any]] = []
        for doc, meta, dist in zip(docs, metas, distances):
            # Chroma cosine space returns distance = 1 - cosine_similarity
            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            results.append(
                {
                    "text": doc,
                    "metadata": meta or {},
                    "distance": float(dist),
                    "similarity_score": round(similarity, 4),
                }
            )
        return results
