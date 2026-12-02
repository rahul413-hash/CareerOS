"""
FastAPI Router for CareerOS RAG Knowledge Base and Advisor.

Provides:
- POST /api/rag/search: Pure FTS5 BM25 chunk retrieval for independent inspection.
- POST /api/rag/advise: Full RAG pipeline combining deterministic keyword matching,
                        FTS5 retrieval, and strictly grounded guidance synthesis.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from schemas import (
    RAGAdviseRequest,
    RAGAdviseResponse,
    RAGChunkResponse,
    RAGSearchRequest,
    RAGSearchResponse,
)
from services.ai_provider import AIProviderInterface, get_ai_provider
from services.rag_pipeline import execute_rag_pipeline
from services.retrieval_service import search_knowledge_base

logger = logging.getLogger("careeros.rag")

router = APIRouter(prefix="/api/rag", tags=["RAG Advisor"])


@router.post(
    "/search",
    response_model=RAGSearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Search ATS Knowledge Base via SQLite FTS5",
    description=(
        "Retrieves up to top_k relevant curated ATS guidance chunks using SQLite FTS5 BM25 ranking. "
        "Operates completely locally with zero external network or hosted vector DB dependencies."
    ),
)
def search_rag_knowledge(payload: RAGSearchRequest) -> RAGSearchResponse:
    """
    Independent retrieval endpoint to test and verify FTS5 retrieval.
    """
    chunks_data = search_knowledge_base(
        query=payload.query,
        target_ats=payload.target_ats,
        top_k=payload.top_k,
    )

    chunk_models = [RAGChunkResponse(**chunk) for chunk in chunks_data]

    # Non-sensitive audit logging (no personal data or full text logged)
    logger.info(
        "RAG search | endpoint=%s | timestamp=%s | target_ats=%s | top_k=%d | query_len=%d | chunks_retrieved=%d",
        "/api/rag/search",
        datetime.now(UTC).isoformat(),
        payload.target_ats,
        payload.top_k,
        len(payload.query),
        len(chunk_models),
    )

    return RAGSearchResponse(
        query=payload.query,
        total_found=len(chunk_models),
        chunks=chunk_models,
    )


@router.post(
    "/advise",
    response_model=RAGAdviseResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Strictly Grounded RAG Resume Guidance",
    description=(
        "Runs deterministic keyword matching, retrieves relevant curated chunks, and "
        "synthesizes recommendations strictly bound to retrieved context and user inputs."
    ),
)
def get_rag_advice(
    payload: RAGAdviseRequest,
    ai_provider: Annotated[AIProviderInterface, Depends(get_ai_provider)],
) -> RAGAdviseResponse:
    """
    RAG Advisor endpoint combining authoritative deterministic scoring with grounded advice.
    """
    pipeline_result: dict[str, Any] = execute_rag_pipeline(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        target_ats=payload.target_ats,
        top_k=payload.top_k,
        ai_provider=ai_provider,
    )

    retrieved_count = len(pipeline_result.get("retrieved_chunks", []))

    # Non-sensitive audit logging (no personal data or full text logged)
    logger.info(
        "RAG advise | endpoint=%s | timestamp=%s | target_ats=%s | top_k=%d | resume_len=%d | job_len=%d | chunks_retrieved=%d",
        "/api/rag/advise",
        datetime.now(UTC).isoformat(),
        payload.target_ats,
        payload.top_k,
        len(payload.resume_text),
        len(payload.job_description),
        retrieved_count,
    )

    return RAGAdviseResponse(**pipeline_result)
