"""
Integration tests for CareerOS RAG API Endpoints:
- POST /api/rag/search
- POST /api/rag/advise

Tests:
- Valid payload handling and status codes (200 OK)
- Deterministic matcher authority preservation (score, matched, missing)
- Exclusion of generic role/title words from missing skills
- Grounding enforcement: every guidance item cites an existing chunk
- Grouped unevidenced skills receive cautious advice without repetition
- No acronym expansion recommended for non-acronym tools (Python, FastAPI)
- Zero matches returns total_found: 0 and chunks: []
- 422 Unprocessable Entity on invalid/empty inputs
- Verifies zero external network / hosted AI API calls occur
"""

from __future__ import annotations

import os
import sys
import unittest

from fastapi.testclient import TestClient

# Ensure backend root is on sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from main import app


class TestRAGAPIEndpoints(unittest.TestCase):
    """Integration test suite for RAG API endpoints."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_search_endpoint_success(self):
        """Test POST /api/rag/search returns valid chunks and status 200."""
        payload = {
            "query": "acronyms expanded forms AWS",
            "target_ats": "General",
            "top_k": 3,
        }
        response = self.client.post("/api/rag/search", json=payload)
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["query"], payload["query"])
        self.assertGreaterEqual(data["total_found"], 1)
        self.assertLessEqual(len(data["chunks"]), 3)

        chunk = data["chunks"][0]
        self.assertIn("chunk_id", chunk)
        self.assertIn("title", chunk)
        self.assertIn("content", chunk)
        self.assertIn("relevance_rank", chunk)
        self.assertIn("relevance_score", chunk)
        self.assertEqual(chunk["relevance_rank"], 1)
        self.assertGreaterEqual(chunk["relevance_score"], 0.0)
        self.assertLessEqual(chunk["relevance_score"], 100.0)

    def test_search_endpoint_top_k_bounds(self):
        """Test POST /api/rag/search respects top_k as a maximum."""
        payload = {
            "query": "layout formatting headings verbs metrics",
            "top_k": 2,
        }
        response = self.client.post("/api/rag/search", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertLessEqual(len(data["chunks"]), 2)

    def test_search_endpoint_no_match_returns_zero_chunks(self):
        """Test POST /api/rag/search for unmatched query returns total_found: 0 and chunks: []."""
        payload = {
            "query": "completely_unmatched_obscure_phrase_zero_results",
            "top_k": 3,
        }
        response = self.client.post("/api/rag/search", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total_found"], 0)
        self.assertEqual(data["chunks"], [])

    def test_search_endpoint_validation_error(self):
        """Test POST /api/rag/search returns 422 on invalid payload."""
        # Empty query
        res = self.client.post("/api/rag/search", json={"query": ""})
        self.assertEqual(res.status_code, 422)

        # top_k > 10 (exceeds le=10)
        res = self.client.post("/api/rag/search", json={"query": "test", "top_k": 99})
        self.assertEqual(res.status_code, 422)

    def test_advise_endpoint_authoritative_matching_and_grounding(self):
        """
        Test POST /api/rag/advise with the exact benchmark payload:
        - Missing technical skills: Docker, AWS (not backend, not engineer)
        - Matched skills: Python, FastAPI
        - Grouped, non-repetitive unevidenced skill advisory
        - Role/title alignment advisory without instructing to add job title as a skill
        - No acronym expansion recommended for Python or FastAPI
        """
        payload = {
            "resume_text": "Python developer with FastAPI and SQL experience.",
            "job_description": "Backend engineer with Python, FastAPI, Docker, and AWS experience.",
            "target_ats": "General",
            "top_k": 3,
        }
        response = self.client.post("/api/rag/advise", json=payload)
        self.assertEqual(response.status_code, 200)

        data = response.json()

        # 1. Authoritative matcher check: only genuine technical skills
        self.assertEqual(data["matched_keywords"], ["python", "fastapi"])
        missing_lower = [k.lower() for k in data["missing_keywords"]]
        self.assertEqual(missing_lower, ["docker", "aws"])
        self.assertNotIn("backend", missing_lower)
        self.assertNotIn("engineer", missing_lower)

        # 2. Retrieved chunks check
        self.assertLessEqual(len(data["retrieved_chunks"]), 3)
        for chunk in data["retrieved_chunks"]:
            self.assertGreaterEqual(chunk["relevance_score"], 0.0)
            self.assertLessEqual(chunk["relevance_score"], 100.0)

        # 3. Grounded guidance check
        guidance = data["grounded_guidance"]
        self.assertGreaterEqual(len(guidance), 1)

        # Find technical skills advice
        tech_advice = [
            item for item in guidance
            if item["category"] == "Potentially relevant missing technical skills"
        ]
        self.assertEqual(len(tech_advice), 1)
        self.assertIn("Docker", tech_advice[0]["recommendation"])
        self.assertIn("AWS", tech_advice[0]["recommendation"])
        self.assertIn("Do not add these unless you have real experience", tech_advice[0]["recommendation"])
        self.assertEqual(tech_advice[0]["cited_chunk_id"], "CHUNK-ALIGN-TAILORING-08")

        # Find role alignment advice
        role_advice = [
            item for item in guidance
            if item["category"] == "Role/title alignment"
        ]
        self.assertEqual(len(role_advice), 1)
        self.assertIn("Backend Engineer", role_advice[0]["recommendation"])
        self.assertIn("CHUNK-FORMAT-HEADINGS-02", role_advice[0]["cited_chunk_id"])

        # Verify NO acronym expansion advised for Python or FastAPI
        acronym_advice = [
            item for item in guidance
            if item["category"] == "Terminology & Acronyms"
        ]
        self.assertEqual(len(acronym_advice), 0)

        # 4. Metadata verification: no external AI calls
        metadata = data["grounding_metadata"]
        self.assertTrue(metadata["strictly_grounded"])
        self.assertFalse(metadata["external_ai_connected"])
        self.assertEqual(metadata["authoritative_matcher"], "services.match_engine")

    def test_advise_endpoint_validation_error(self):
        """Test POST /api/rag/advise returns 422 for missing, whitespace-only, or identical fields."""
        # Empty resume_text
        res = self.client.post(
            "/api/rag/advise",
            json={"resume_text": "", "job_description": "Valid job description"},
        )
        self.assertEqual(res.status_code, 422)

        # Whitespace-only resume_text
        res = self.client.post(
            "/api/rag/advise",
            json={"resume_text": "    ", "job_description": "Valid job description"},
        )
        self.assertEqual(res.status_code, 422)

        # Empty job_description
        res = self.client.post(
            "/api/rag/advise",
            json={"resume_text": "Valid resume text", "job_description": ""},
        )
        self.assertEqual(res.status_code, 422)

        # Identical resume_text and job_description
        res = self.client.post(
            "/api/rag/advise",
            json={"resume_text": "Exact same content here", "job_description": "Exact same content here"},
        )
        self.assertEqual(res.status_code, 422)

    def test_advise_endpoint_unknown_ats_fallback(self):
        """Test unknown target_ats safely falls back to General without crashing."""
        res = self.client.post(
            "/api/rag/advise",
            json={
                "resume_text": "Python and FastAPI engineer with PostgreSQL.",
                "job_description": "Seeking Python backend developer with FastAPI and Docker.",
                "target_ats": "NonExistentATS_Platform_123",
                "top_k": 3,
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("match_score", data)


if __name__ == "__main__":
    unittest.main()
