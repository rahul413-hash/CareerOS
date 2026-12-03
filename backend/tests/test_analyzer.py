import os
import sys
import unittest
from io import BytesIO

import pymupdf

# Ensure backend root is on sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from fastapi.testclient import TestClient

from main import app
from services.ats_rules import generate_ats_feedback
from services.keyword_extractor import extract_keywords
from services.match_engine import calculate_match_score, compare_keywords
from services.pdf_extractor import PDFExtractionError, extract_text_from_pdf
from services.text_cleaner import (
    clean_whitespace,
    normalize_text,
    strip_punctuation,
    tokenize,
)
from services.truth_check import audit_resume_truth


def create_in_memory_pdf(text: str) -> bytes:
    """Helper to generate a valid PDF byte string for testing."""
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((50, 50), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


class TestModularServices(unittest.TestCase):
    """Unit tests for standalone service functions across services/."""

    def test_text_cleaner(self):
        self.assertEqual(normalize_text("  React.js   TypeScript  \n Python "), "react.js typescript python")
        self.assertEqual(clean_whitespace("  hello   world  "), "hello world")
        self.assertEqual(strip_punctuation("React, TypeScript & Python!"), "React  TypeScript   Python ")
        self.assertEqual(tokenize("React, TypeScript & Python!"), ["react", "typescript", "python"])

    def test_keyword_extractor_known_terms(self):
        text = "Experienced Senior Engineer with React, TypeScript, Next.js, and CI/CD deployment pipelines."
        keywords = extract_keywords(text)
        self.assertIn("react", keywords)
        self.assertIn("typescript", keywords)
        self.assertIn("next.js", keywords)
        self.assertIn("ci/cd", keywords)

    def test_keyword_extractor_filters_stop_words(self):
        text = (
            "We need and want a strong team candidate looking for work "
            "with experience, ability, and leadership."
        )
        keywords = extract_keywords(text)
        self.assertEqual(keywords, [])
        for generic in ("need", "want", "looking", "experience", "strong", "ability", "team", "work", "this", "with", "candidate"):
            self.assertNotIn(generic, keywords)

    def test_keyword_extractor_multi_word_and_certifications(self):
        text = "We need Python, CI/CD, REST API, C++, and AWS Certified Solutions Architect."
        keywords = extract_keywords(text)
        self.assertNotIn("need", keywords)
        self.assertIn("python", keywords)
        self.assertIn("ci/cd", keywords)
        self.assertIn("rest api", keywords)
        self.assertIn("c++", keywords)
        self.assertIn("aws certified solutions architect", keywords)
        self.assertNotIn("aws", keywords)

    def test_match_engine_compare_and_score(self):
        resume_kws = ["react", "typescript", "python"]
        job_kws = ["react", "typescript", "docker", "kubernetes"]

        matched, missing = compare_keywords(resume_kws, job_kws)
        self.assertEqual(matched, ["react", "typescript"])
        self.assertEqual(missing, ["docker", "kubernetes"])

        score = calculate_match_score(matched, job_kws)
        self.assertEqual(score, 50)

    def test_ats_rules_feedback(self):
        feedback = generate_ats_feedback(
            target_ats="Workday",
            match_score=85,
            matched_keywords=["react", "typescript"],
            missing_keywords=["docker"],
            resume_text="Senior Dev with 5 years experience"
        )
        self.assertEqual(feedback["platform"], "Workday")
        self.assertIn("Workday", feedback["platform_tip"])
        self.assertIn("Excellent", feedback["summary"])
        self.assertTrue(any("docker" in rec for rec in feedback["recommendations"]))

    def test_truth_check_service(self):
        resume = "Senior Software Engineer. Increased throughput by 45% across 12 services and led 6 developers."
        audit = audit_resume_truth(resume)
        self.assertTrue(audit["has_metrics"])
        self.assertGreater(audit["credibility_score"], 60)
        self.assertIn("increased", audit["action_verbs"])

    def test_pdf_extractor_valid_and_corrupt(self):
        valid_pdf = create_in_memory_pdf("Jane Doe - Python & FastAPI Engineer")
        extracted = extract_text_from_pdf(valid_pdf)
        self.assertIn("FastAPI", extracted)

        with self.assertRaises(PDFExtractionError):
            extract_text_from_pdf(b"Corrupted bytes")


class TestAPIEndpoints(unittest.TestCase):
    """Integration test for API routers."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_root_health(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")

    def test_post_analyze(self):
        payload = {
            "resume_text": "Experienced Frontend Developer with React, TypeScript, Tailwind, and Jest.",
            "job_description": "We need a Senior React Developer proficient in React, TypeScript, Jest, Next.js, and Docker.",
            "target_ats": "Workday"
        }
        response = self.client.post("/api/analyze", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("match_score", data)
        self.assertIn("matched_keywords", data)
        self.assertIn("missing_keywords", data)
        self.assertIn("ats_feedback", data)
        self.assertEqual(data["ats_feedback"]["platform"], "Workday")
        self.assertNotIn("need", data["matched_keywords"])
        self.assertNotIn("need", data["missing_keywords"])

    def test_post_analyze_upload(self):
        pdf_bytes = create_in_memory_pdf("Python backend engineer with FastAPI, Docker, and PostgreSQL.")
        files = {"file": ("resume.pdf", BytesIO(pdf_bytes), "application/pdf")}
        data = {"job_description": "Seeking Python engineer with FastAPI and Kubernetes.", "target_ats": "Lever"}
        response = self.client.post("/api/analyze-upload", files=files, data=data)
        self.assertEqual(response.status_code, 200)
        res_data = response.json()
        self.assertIn("python", res_data["matched_keywords"])
        self.assertIn("fastapi", res_data["matched_keywords"])

    def test_tracker_crud(self):
        # Create
        res_create = self.client.post("/api/tracker", json={
            "company": "Vercel",
            "role": "Frontend Architect",
            "status": "Applied",
            "notes": "Applied via site"
        })
        self.assertEqual(res_create.status_code, 201)
        job_id = res_create.json()["id"]

        # List
        res_list = self.client.get("/api/tracker")
        self.assertEqual(res_list.status_code, 200)
        self.assertTrue(any(j["id"] == job_id for j in res_list.json()))

        # Patch
        res_patch = self.client.patch(f"/api/tracker/{job_id}", json={"status": "Interview"})
        self.assertEqual(res_patch.status_code, 200)
        self.assertEqual(res_patch.json()["status"], "Interview")

        # Delete
        res_del = self.client.delete(f"/api/tracker/{job_id}")
        self.assertEqual(res_del.status_code, 204)

    def test_auth_register_and_login(self):
        test_email = f"user_{os.getpid()}@example.com"
        reg_res = self.client.post("/api/auth/register", json={
            "email": test_email,
            "password": "securepassword123",
            "full_name": "Test User"
        })
        self.assertEqual(reg_res.status_code, 201)
        token = reg_res.json()["access_token"]
        self.assertTrue(token.startswith("cos_"))

        login_res = self.client.post("/api/auth/login", json={
            "email": test_email,
            "password": "securepassword123"
        })
        self.assertEqual(login_res.status_code, 200)

    def test_resume_text_privacy_when_history_disabled(self):
        secret_resume = "Confidential resume text with React, Python, and Docker."
        res = self.client.post("/api/analyze", json={
            "resume_text": secret_resume,
            "job_description": "Looking for React and Docker developer.",
            "save_history": False
        })
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.json()["history_saved"])

        # Verify from database that resume_text is null
        history = self.client.get("/api/analyses?limit=1").json()
        self.assertGreater(len(history), 0)
        self.assertIsNone(history[0]["resume_text"])

    def test_resume_text_saved_only_with_explicit_consent(self):
        consented_resume = "Opted in resume with Python, React, and Kubernetes."
        res = self.client.post("/api/analyze", json={
            "resume_text": consented_resume,
            "job_description": "Looking for Python and Kubernetes developer.",
            "save_history": True
        })
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["history_saved"])

        # Verify from database that resume_text was persisted
        history = self.client.get("/api/analyses?limit=1").json()
        self.assertGreater(len(history), 0)
        self.assertEqual(history[0]["resume_text"], consented_resume)



if __name__ == "__main__":
    unittest.main()
