# CareerOS Backend

FastAPI backend for CareerOS: ATS Resume Analyzer, Curated RAG Advisor, Document Extraction, Job Tracker, Credibility Auditing, and Authentication services.

---

## Architecture & Minimal RAG Overview

CareerOS includes an embedded, privacy-first **Retrieval-Augmented Generation (RAG)** pipeline:
- **Local SQLite FTS5**: All ATS and resume guidance is stored locally in SQLite with native full-text indexing and BM25 ranking (`kb_chunks_fts`).
- **Zero Hosted AI APIs**: No external network requests, vector databases (Chroma/Pinecone), or hosted LLM API keys are required.
- **Authoritative Deterministic Matcher**: Match scores and extracted keyword sets remain strictly authoritative and are never hallucinated or inflated.
- **Strict Grounding**: Guidance items cite specific curated knowledge chunks, quote verified guidance, and identify the user input triggers.
- **Skill Integrity Protection**: The system differentiates technical skills from role titles and qualifications. Unevidenced missing skills explicitly warn the user not to fabricate experience on their resume.

---

## Setup & Local Development

### 1. Prerequisites
- Python 3.11 or higher (Python 3.13 recommended)

### 2. Create and Activate Virtual Environment
```powershell
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Activate virtual environment (Windows Command Prompt)
.venv\Scripts\activate.bat

# Activate virtual environment (macOS / Linux)
source .venv/bin/activate
```

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
pip install pytest ruff
```

### 4. Run the Backend Server
```powershell
py -3.13 -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
*(Or double-click `run_backend.bat`)*

- **Root Health Check**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Swagger Documentation (Interactive UI)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc Documentation**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### 5. Run Automated Tests
```powershell
# Run with pytest
py -3.13 -m pytest

# Run with standard library unittest
py -3.13 -m unittest discover -s tests -p "test_*.py"
```

### 6. Run Ruff Linter
```powershell
# Lint check on new RAG and matcher modules
py -3.13 -m ruff check services/keyword_extractor.py services/match_engine.py services/rag_storage.py services/retrieval_service.py services/rag_pipeline.py routers/rag_advisor.py tests/test_rag_retrieval.py tests/test_rag_api.py

# Lint check across entire repository
py -3.13 -m ruff check .
```

---

## API Endpoints

### 1. RAG Advisor & Retrieval (`routers/rag_advisor.py`)

#### `POST /api/rag/search`
Retrieves up to `top_k` curated guidance chunks from SQLite FTS5 using BM25 ranking. `top_k` acts strictly as a maximum ceiling.

**Example Request:**
```json
POST /api/rag/search
Content-Type: application/json

{
  "query": "ATS safe resume formatting",
  "target_ats": "General",
  "top_k": 3
}
```

**Example Response (`200 OK`):**
```json
{
  "query": "ATS safe resume formatting",
  "total_found": 3,
  "chunks": [
    {
      "chunk_id": "CHUNK-FORMAT-LAYOUT-01",
      "title": "Machine-Readable Layout Structure",
      "category": "formatting",
      "target_ats": "General",
      "content": "Use a simple, single-column, machine-readable layout...",
      "relevance_rank": 1,
      "relevance_score": 90.0
    }
  ]
}
```

#### `POST /api/rag/advise`
Executes authoritative deterministic keyword matching, retrieves relevant curated chunks, and generates grounded advice.

**Validation Rules:**
- `resume_text` and `job_description` must not be empty or whitespace-only (returns `422`).
- `resume_text` and `job_description` cannot be identical (returns `422`).
- Safe handling of long inputs (up to 100,000 characters).
- Unknown `target_ats` platforms fall back safely to `"General"`.
- Missing skills are classified (`technical_skill`, `role_or_title`, `soft_skill`, `qualification`). Generic titles like `"backend"` or `"engineer"` are never treated as missing skills.

**Example Request:**
```json
POST /api/rag/advise
Content-Type: application/json

{
  "resume_text": "Python developer with FastAPI and SQL experience.",
  "job_description": "Backend engineer with Python, FastAPI, Docker, and AWS experience.",
  "target_ats": "General",
  "top_k": 3
}
```

**Example Response (`200 OK`):**
```json
{
  "match_score": 50,
  "matched_keywords": ["python", "fastapi"],
  "missing_keywords": ["docker", "aws"],
  "retrieved_chunks": [
    {
      "chunk_id": "CHUNK-ALIGN-TAILORING-08",
      "title": "Tailoring Without Fabrication",
      "category": "keyword_alignment",
      "target_ats": "General",
      "content": "When you identify missing keywords from a job posting, only add those for which you have verifiable experience...",
      "relevance_rank": 1,
      "relevance_score": 90.0
    }
  ],
  "grounded_guidance": [
    {
      "category": "Potentially relevant missing technical skills",
      "recommendation": "For missing technical skills (Docker, AWS): Do not add these unless you have real experience with them. Consider gaining evidence through a project, course, or work experience.",
      "cited_chunk_id": "CHUNK-ALIGN-TAILORING-08",
      "chunk_quote_or_paraphrase": "When you identify missing keywords from a job posting, only add those for which you have verifiable experience...",
      "user_input_trigger": "Missing technical skills without resume evidence: ['docker', 'aws']"
    },
    {
      "category": "Role/title alignment",
      "recommendation": "The job posting specifies the target role 'Backend Engineer'. Align your professional summary and headline with this target role without treating job titles as keyword-stuffing tokens.",
      "cited_chunk_id": "CHUNK-FORMAT-HEADINGS-02",
      "chunk_quote_or_paraphrase": "Use clear, conventional section headings such as 'Work Experience', 'Education', 'Skills', and 'Summary'...",
      "user_input_trigger": "Target role detected in job posting: 'Backend Engineer'"
    }
  ],
  "grounding_metadata": {
    "total_chunks_retrieved": 3,
    "top_k_requested": 3,
    "strictly_grounded": true,
    "external_ai_connected": false,
    "authoritative_matcher": "services.match_engine"
  }
}
```

---

### 2. Core ATS Analyzer & Parser Endpoints
- `POST /api/analyze`: Deterministic match score, keyword comparison, and rule-based platform feedback.
- `POST /api/analyze-upload`: Multipart upload for parsing PDF resumes using PyMuPDF and matching against a job posting.
- `GET /api/analyses`: User analysis history (when opted-in).

### 3. Application Tracker Endpoints
- `GET /api/tracker` or `GET /api/jobs`: List user job applications.
- `POST /api/tracker` or `POST /api/jobs`: Create a new application entry.
- `PUT /api/tracker/{id}`: Update application status (`Saved`, `Applied`, `Interview`, `Offer`, `Rejected`).
- `DELETE /api/tracker/{id}`: Remove application record.

### 4. Health & System Endpoints
- `GET /` & `GET /health`: System health status and timestamp.

---

## Privacy & Security

- **In-Memory Analysis by Default**: Resumes are parsed in-memory and discarded. Content is never saved to the database unless the user explicitly passes `save_history: true`.
- **Non-Sensitive Request Logging**: RAG request logging records timestamps, endpoint paths, input lengths, and chunk counts only. Full resume text, job posting text, and personal data are strictly excluded from logs.
