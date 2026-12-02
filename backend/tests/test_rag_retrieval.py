"""
Unit tests for SQLite FTS5 RAG Retrieval Service.

Tests:
- FTS5 table initialization and seeding
- Query sanitization against operator injection
- Term matching and BM25 ranking
- top_k enforced as a maximum
- Normalized relevance_score (0-100) and rank order (1, 2, ...)
- Non-matching queries return empty results without forced fillers
"""

from __future__ import annotations

import os
import sys
import unittest

# Ensure backend root is on sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from services.keyword_extractor import classify_term
from services.rag_storage import init_rag_db
from services.retrieval_service import (
    normalize_bm25_score,
    sanitize_fts_query,
    search_knowledge_base,
)


class TestRAGRetrieval(unittest.TestCase):
    """Unit tests for FTS5 full-text indexing and retrieval."""

    def setUp(self):
        # Use isolated in-memory SQLite database for clean test isolation
        self.conn = init_rag_db(db_path=":memory:", force_reseed=True)

    def tearDown(self):
        self.conn.close()

    def test_fts5_indexing_and_seeding(self):
        """Verify all curated knowledge base chunks are indexed in SQLite and FTS5."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) AS count FROM kb_chunks;")
        rel_count = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM kb_chunks_fts;")
        fts_count = cursor.fetchone()["count"]

        self.assertGreaterEqual(rel_count, 10)
        self.assertEqual(rel_count, fts_count)

    def test_query_sanitization(self):
        """Verify query strings with quotes, operators, and punctuation are sanitized."""
        dirty_query = ' "Workday":: AND layout (columns)* OR NOT NEAR '
        sanitized = sanitize_fts_query(dirty_query)

        # Operator words AND, OR, NOT, NEAR should be stripped from tokens
        self.assertNotIn('"AND"', sanitized)
        self.assertNotIn('"NOT"', sanitized)
        self.assertNotIn('"NEAR"', sanitized)
        # Legitimate terms should be safely quoted
        self.assertIn('"Workday"', sanitized)
        self.assertIn('"layout"', sanitized)
        self.assertIn('"columns"', sanitized)

        # Empty or punctuation-only strings should return empty string
        self.assertEqual(sanitize_fts_query(""), "")
        self.assertEqual(sanitize_fts_query("   "), "")
        self.assertEqual(sanitize_fts_query("!@#$%^&*()_+:"), "")

    def test_correct_chunks_retrieved_for_query(self):
        """Verify queries retrieve conceptually matching chunks without hallucination."""
        # Acronym query
        results = search_knowledge_base(
            query="acronym expanded forms abbreviation",
            top_k=4,
            conn=self.conn,
        )
        self.assertGreaterEqual(len(results), 1)
        chunk_ids = [r["chunk_id"] for r in results]
        self.assertIn("CHUNK-KEYWORD-ACRONYMS-10", chunk_ids)

        # Metrics and quantification query
        results = search_knowledge_base(
            query="quantifying metrics percentages impact",
            top_k=4,
            conn=self.conn,
        )
        self.assertGreaterEqual(len(results), 1)
        chunk_ids = [r["chunk_id"] for r in results]
        self.assertIn("CHUNK-BULLET-METRICS-07", chunk_ids)

    def test_top_k_is_respected_as_maximum(self):
        """Verify top_k acts as a ceiling and does not force arbitrary minimums."""
        # Broad query matching multiple chunks
        query = "formatting layout headings fonts tables"

        res_k1 = search_knowledge_base(query=query, top_k=1, conn=self.conn)
        self.assertEqual(len(res_k1), 1)

        res_k2 = search_knowledge_base(query=query, top_k=2, conn=self.conn)
        self.assertLessEqual(len(res_k2), 2)

        res_k3 = search_knowledge_base(query=query, top_k=3, conn=self.conn)
        self.assertLessEqual(len(res_k3), 3)

    def test_no_forced_filler_chunks_on_unrelated_query(self):
        """Verify completely unrelated queries return empty results, not forced fillers."""
        results = search_knowledge_base(
            query="supercalifragilistic12345xyznonexistent",
            top_k=4,
            conn=self.conn,
        )
        self.assertEqual(results, [])

    def test_relevance_rank_and_score_normalization(self):
        """Verify rank is positive sequence (1, 2, ...) and score is bounded [0, 100]."""
        results = search_knowledge_base(
            query="layout columns machine readable",
            top_k=3,
            conn=self.conn,
        )
        self.assertTrue(len(results) > 0)

        for idx, item in enumerate(results):
            # Rank must be 1-indexed and match position
            self.assertEqual(item["relevance_rank"], idx + 1)
            # Score must be non-negative, bounded, and labeled heuristic
            self.assertGreaterEqual(item["relevance_score"], 0.0)
            self.assertLessEqual(item["relevance_score"], 100.0)

    def test_score_normalization_math(self):
        """Verify score normalization helper properties."""
        score_top = normalize_bm25_score(-10.0, -10.0)
        self.assertEqual(score_top, 90.0)

        score_half = normalize_bm25_score(-5.0, -10.0)
        self.assertEqual(score_half, 45.0)

        # Zero magnitude edge cases
        self.assertEqual(normalize_bm25_score(0.0, 0.0), 50.0)

    def test_matcher_classification(self):
        """Verify keyword classification into technical_skill, role_or_title, qualification, soft_skill."""
        self.assertEqual(classify_term("Docker"), "technical_skill")
        self.assertEqual(classify_term("Backend Engineer"), "role_or_title")
        self.assertEqual(classify_term("Bachelor’s degree"), "qualification")
        self.assertEqual(classify_term("Bachelor's degree"), "qualification")
        self.assertEqual(classify_term("Leadership"), "soft_skill")

    def test_search_no_match_returns_zero_chunks(self):
        """Verify searching for an unmatched term returns total_found: 0 and chunks: []."""
        results = search_knowledge_base(
            query="unmatched_obscure_phrase_zero_results",
            top_k=4,
            conn=self.conn,
        )
        self.assertEqual(results, [])
        self.assertEqual(len(results), 0)


if __name__ == "__main__":
    unittest.main()

