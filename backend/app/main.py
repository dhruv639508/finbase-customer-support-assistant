"""FastAPI application entrypoint for the FinBase Customer Support Assistant."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import CORS_ORIGINS
from app.routes.chat import router as chat_router
from app.services.retriever import get_vector_store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="FinBase Customer Support Assistant API",
    description="Strictly grounded RAG customer support assistant powered by ChromaDB and Gemini.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


@app.get("/", tags=["health"])
def root() -> dict[str, str]:
    return {"service": "FinBase Customer Support Assistant", "status": "running"}


@app.get("/api/health", tags=["health"])
def health_check() -> dict[str, object]:
    """Check API health and indexed ChromaDB chunk counts."""
    store = get_vector_store()
    return {
        "status": "ok",
        "total_chunks": store.count(),
        "sources": store.get_counts_by_source(),
    }
