"""Centralized configuration for the FinBase Customer Support Assistant backend."""

from pathlib import Path
import os
from dotenv import load_dotenv

# Resolve paths relative to backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
VECTOR_STORE_DIR = BACKEND_DIR / "vector_store"

# Load environment variables from backend/.env
load_dotenv(BACKEND_DIR / ".env")

# PDF filename -> category mapping
PDF_CATEGORIES: dict[str, str] = {
    "sample_1.pdf": "fixed_deposits_wealth",
    "sample_2.pdf": "payments_upi",
    "sample_3.pdf": "credit_cards",
    "sample_4.pdf": "savings_banking",
    "sample_5.pdf": "personal_loans",
    "sample_6.pdf": "kyc_security",
}

# Gemini API settings
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# RAG & Vector Store settings
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "gemini-embedding-2")
EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "768"))
CHROMA_COLLECTION_NAME: str = os.getenv("CHROMA_COLLECTION_NAME", "finbase_knowledge_base")
CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "700"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "100"))
TOP_K: int = int(os.getenv("TOP_K", "4"))
# Minimum cosine similarity (1 - cosine_distance) required to keep a chunk.
SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.25"))

# CORS settings
_raw_cors = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173",
)
CORS_ORIGINS: list[str] = [origin.strip() for origin in _raw_cors.split(",") if origin.strip()]

# Grounding fallback message
INSUFFICIENT_CONTEXT_MESSAGE: str = (
    "I'm sorry, I couldn't find enough information in the FinBase knowledge base "
    "to answer your question accurately. Please rephrase your question or contact "
    "FinBase Customer Support for further assistance."
)
