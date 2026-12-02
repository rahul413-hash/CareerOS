"""
SQLite FTS5 Retrieval Service for CareerOS RAG Pipeline.

Implements sanitized full-text queries, BM25 ranking, rank-based heuristic
scoring (0-100), and top_k maximum limits without injecting forced fillers.
"""

from __future__ import annotations

import re
import sqlite3
from typing import Any

from .rag_storage import init_rag_db

FTS_RESERVED_WORDS = {"AND", "OR", "NOT", "NEAR"}


def sanitize_fts_query(raw_query: str) -> str:
    """
    Sanitize raw query input to prevent FTS5 syntax errors.
    Extracts alphanumeric terms, excludes FTS operator words, and formats
    terms as quoted disjunctive expressions for safe matching.
    """
    if not raw_query or not raw_query.strip():
        return ""

    # Split into candidate tokens and strip characters outside [a-zA-Z0-9_\-]
    raw_tokens = raw_query.strip().split()
    clean_tokens: list[str] = []

    for token in raw_tokens:
        clean = re.sub(r"[^a-zA-Z0-9_\-]", "", token)
        # Token must contain at least one alphanumeric character and not be a reserved word
        if clean and any(c.isalnum() for c in clean) and clean.upper() not in FTS_RESERVED_WORDS:
            clean_tokens.append(clean)

    if not clean_tokens:
        return ""

    # Format tokens with literal quotes joined by OR for disjunctive BM25 scoring
    return " OR ".join(f'"{t}"' for t in clean_tokens)


def normalize_bm25_score(raw_bm25: float, best_bm25: float) -> float:
    """
    Normalize SQLite FTS5 BM25 score into a 0-100 confidence-style heuristic.

    SQLite FTS5 returns negative values where lower/more negative values represent
    higher relevance. This function maps relative BM25 scores into a bounded [10.0, 95.0]
    heuristic range. It is clearly a heuristic score, not a probability.
    """
    best_magnitude = abs(best_bm25)
    current_magnitude = abs(raw_bm25)

    if best_magnitude == 0.0 or current_magnitude == 0.0:
        return 50.0

    ratio = current_magnitude / best_magnitude
    # Scale from 10.0 to 90.0 based on ratio relative to top hit
    heuristic = round(max(10.0, min(95.0, 90.0 * ratio)), 1)
    return heuristic


def search_knowledge_base(
    query: str,
    target_ats: str | None = None,
    top_k: int = 4,
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve up to top_k relevant knowledge chunks from SQLite FTS5 using BM25.

    Rules enforced:
    - top_k is a MAXIMUM, not a minimum. If 1 or 2 chunks match, only those are returned.
    - Zero general filler chunks are forced into the result set.
    - If query has no matches, an empty list is returned.
    - Relevance is returned as:
        - relevance_rank (1, 2, 3...)
        - relevance_score (normalized 0-100 heuristic confidence score)
    """
    if top_k <= 0:
        return []

    safe_query = sanitize_fts_query(query)
    if not safe_query:
        return []

    should_close = False
    if conn is None:
        conn = init_rag_db()
        should_close = True

    try:
        cursor = conn.cursor()

        # Execute BM25 search ordered by rank ascending (most negative = most relevant)
        sql = """
            SELECT chunk_id, title, category, target_ats, content, bm25(kb_chunks_fts) AS raw_rank
            FROM kb_chunks_fts
            WHERE kb_chunks_fts MATCH ?
            ORDER BY raw_rank ASC
            LIMIT ?;
        """
        cursor.execute(sql, (safe_query, max(1, top_k)))
        rows = cursor.fetchall()

        if not rows:
            return []

        best_bm25 = rows[0]["raw_rank"]
        results: list[dict[str, Any]] = []

        for index, row in enumerate(rows):
            rank = index + 1
            raw_bm25 = row["raw_rank"]
            score = normalize_bm25_score(raw_bm25, best_bm25)

            results.append(
                {
                    "chunk_id": row["chunk_id"],
                    "title": row["title"],
                    "category": row["category"],
                    "target_ats": row["target_ats"],
                    "content": row["content"],
                    "relevance_rank": rank,
                    "relevance_score": score,
                }
            )

        return results
    finally:
        if should_close and conn:
            conn.close()
