"""Evaluation script for the FinBase RAG pipeline (retrieval + optional end-to-end LLM)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Ensure backend/ is importable when run directly
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import SIMILARITY_THRESHOLD, TOP_K
from app.services.llm_service import LLMConfigurationError, LLMService
from app.services.retriever import retrieve_relevant_chunks

QUESTIONS_FILE = Path(__file__).resolve().parent / "test_questions.json"


def load_test_questions(path: Path = QUESTIONS_FILE) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def evaluate(
    questions: list[dict[str, Any]],
    top_k: int = TOP_K,
    threshold: float = SIMILARITY_THRESHOLD,
    run_llm: bool = False,
) -> dict[str, Any]:
    llm = LLMService() if run_llm else None
    results: list[dict[str, Any]] = []
    retrieval_hits = 0
    grounded_matches = 0
    total_answerable = 0

    for item in questions:
        qid = item["id"]
        question = item["question"]
        expected_source = item.get("expected_source")
        expected_grounded = bool(item.get("expected_grounded", True))

        chunks = retrieve_relevant_chunks(
            question=question,
            top_k=top_k,
            similarity_threshold=threshold,
        )
        retrieved_sources = [c["metadata"].get("source") for c in chunks]
        top_score = chunks[0]["similarity_score"] if chunks else 0.0

        source_hit = None
        if expected_grounded and expected_source:
            total_answerable += 1
            source_hit = expected_source in retrieved_sources
            if source_hit:
                retrieval_hits += 1

        entry: dict[str, Any] = {
            "id": qid,
            "question": question,
            "expected_source": expected_source,
            "expected_grounded": expected_grounded,
            "retrieved_sources": retrieved_sources,
            "top_similarity": top_score,
            "source_hit": source_hit,
        }

        if run_llm and llm is not None:
            try:
                answer, is_grounded = llm.generate_answer(question, chunks)
                entry["answer"] = answer
                entry["actual_grounded"] = is_grounded
                entry["grounded_match"] = is_grounded == expected_grounded
                if entry["grounded_match"]:
                    grounded_matches += 1
            except LLMConfigurationError as exc:
                entry["error"] = str(exc)

        results.append(entry)

    summary = {
        "total_questions": len(questions),
        "answerable_questions": total_answerable,
        "retrieval_hits": retrieval_hits,
        "retrieval_hit_rate": round(retrieval_hits / total_answerable, 3)
        if total_answerable
        else 0.0,
    }
    if run_llm:
        summary["grounded_matches"] = grounded_matches
        summary["grounded_accuracy"] = round(grounded_matches / len(questions), 3) if questions else 0.0

    return {"summary": summary, "results": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate FinBase RAG pipeline.")
    parser.add_argument("--llm", action="store_true", help="Also run Gemini answer generation.")
    parser.add_argument("--top-k", type=int, default=TOP_K, help="Number of chunks to retrieve.")
    parser.add_argument(
        "--threshold",
        type=float,
        default=SIMILARITY_THRESHOLD,
        help="Minimum cosine similarity threshold.",
    )
    args = parser.parse_args()

    questions = load_test_questions()
    report = evaluate(
        questions=questions,
        top_k=args.top_k,
        threshold=args.threshold,
        run_llm=args.llm,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
