# CareerOS 🎯

**ATS Resume Analyzer with RAG-Grounded Career Advice**

CareerOS is a local-first portfolio project that scores how well a resume matches a job description and provides grounded, source-cited improvement advice. It is a **local prototype**, not a production ATS.

---

## ⚠️ Limitations

- **Score = keyword overlap**, not an employer ATS prediction or hiring probability.
- Advice is retrieved from a small synthetic knowledge base (10 chunks). It is not personalised career counselling.
- The optional local language model (Qwen2.5-1.5B) can hallucinate. Its output is validated and falls back to deterministic advice on failure.
- No authentication, no production database, no cloud services required. SQLite is used by default.
- Tested on Windows with Python 3.13 and an NVIDIA Quadro T2000 (4 GB VRAM). Other platforms should work but are untested.

---

## ✅ What Works

| Feature | Status |
|---------|--------|
| Keyword overlap score (0–100) | ✅ Stable |
| Matched / missing keyword lists | ✅ Stable |
| RAG-grounded advice (deterministic) | ✅ Stable |
| PDF resume upload & text extraction | ✅ Stable |
| ATS compatibility audit (Workday / Taleo / Greenhouse / Lever / iCIMS) | ✅ Stable |
| Truth & credibility checker | ✅ Stable |
| Optional local LLM advice (Qwen2.5-1.5B-Instruct) | 🧪 Experimental, opt-in |
| Application tracker (Kanban) | ✅ Stable (SQLite) |
| Supabase / PostgreSQL backend | 🔌 Optional, not required |

---

## 🏗️ Architecture

```
frontend/index.html  (served via http://127.0.0.1:5500)
        │
        ▼ POST /api/analyze         POST /api/rag/advise
backend/routers/analyze.py          backend/routers/rag_advisor.py
        │                                   │
        ▼                                   ▼
services/match_engine.py        services/rag_pipeline.py
  keyword overlap score           retrieval_service.py (SQLite FTS5 BM25)
                                          │
                                  services/ai_provider.py
                                  ┌───────┴────────────────┐
                          GroundedLocalProvider    HuggingFaceLocalProvider
                          (default, deterministic) (opt-in, Qwen2.5-1.5B)
```

**Score formula:** `len(matched_keywords) / len(jd_keywords) × 100`  
No machine-learning scoring. No employer ATS simulation.

---

## 🚀 Setup

### Prerequisites

- Python 3.10 – 3.13
- Modern browser (Chrome, Edge, Firefox)
- Git

### 1 — Clone and create the virtual environment

```bash
git clone https://github.com/YOUR_USERNAME/CareerOS.git
cd CareerOS

# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 2 — Install backend dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3 — Configure environment variables

```bash
# From the backend/ directory
copy .env.example .env     # Windows
cp .env.example .env       # macOS / Linux
```

Edit `.env`. For local development the defaults work without any changes:

```env
DATABASE_URL=sqlite:///./careeros.db
CAREEROS_AI_PROVIDER=grounded_local
```

Supabase fields are **optional** — leave the placeholder values and the app falls back to SQLite automatically.

Generate a real `SECRET_KEY` with:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 4 — Start the backend

```bash
# From the backend/ directory, with .venv activated
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

API docs: http://127.0.0.1:8000/docs

### 5 — Start the frontend

Open a **second terminal** in the project root:

```bash
# Windows (from project root)
cd frontend
py -3 -m http.server 5500
```

Then open **http://127.0.0.1:5500** in your browser.

> **Important:** Always open the frontend via `http://127.0.0.1:5500`, not by double-clicking `index.html`. Opening a `file://` URL causes CORS errors because the browser blocks cross-origin requests to `localhost`.

---

## 🤖 Optional Local Language Model

Requires a GPU with ≥ 4 GB VRAM. Tested: NVIDIA Quadro T2000 Max-Q (4 GB), CUDA 12.4.

### Install PyTorch + model dependencies

```bash
# From project root, with .venv activated
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install transformers accelerate
```

### Enable the model

In `backend/.env`:
```env
CAREEROS_AI_PROVIDER=huggingface
CAREEROS_HF_MODEL=Qwen/Qwen2.5-1.5B-Instruct
```

The model is downloaded to your Hugging Face cache on first use (~3 GB). Model weights are excluded from this repository by `.gitignore`.

**Fallback behaviour:** If GPU memory is insufficient, generation fails, or model output fails validation, the app automatically falls back to `GroundedLocalProvider` (deterministic) and reports `fallback_reason` in the API response.

---

## 🧪 Running Tests

```bash
cd backend
# With .venv activated:
python -m pytest tests -v
```

Expected: **36 tests pass** in ~8 seconds (no GPU invoked under pytest).

---

## 📂 Project Structure

```
CareerOS/
├── .gitignore
├── README.md
├── run_backend.bat              # Windows quick-start (activates .venv automatically)
├── backend/
│   ├── .env.example             # Safe template — copy to .env and fill in
│   ├── main.py                  # FastAPI app, CORS config
│   ├── requirements.txt
│   ├── database.py              # SQLAlchemy engine (SQLite default, Supabase optional)
│   ├── models.py                # ORM models
│   ├── schemas.py               # Pydantic v2 request/response schemas
│   ├── supabase_schema.sql      # Optional Supabase PostgreSQL schema with RLS
│   ├── routers/
│   │   ├── analyze.py           # POST /api/analyze  — scoring endpoint
│   │   ├── rag_advisor.py       # POST /api/rag/advise — RAG advice endpoint
│   │   ├── uploads.py           # PDF upload & extraction
│   │   ├── tracker.py           # Job application CRUD
│   │   ├── feedback.py          # User feedback
│   │   ├── auth.py              # Authentication (Supabase-optional)
│   │   └── health.py            # GET /health
│   ├── services/
│   │   ├── match_engine.py      # Keyword overlap scorer (authoritative score)
│   │   ├── keyword_extractor.py # Salient keyword extraction from JD
│   │   ├── rag_pipeline.py      # Retrieve → rank → generate advice
│   │   ├── retrieval_service.py # SQLite FTS5 BM25 retrieval
│   │   ├── ai_provider.py       # Provider factory (grounded_local | huggingface)
│   │   ├── hf_provider.py       # HuggingFaceLocalProvider (Qwen2.5-1.5B)
│   │   ├── ats_rules.py         # ATS platform rule auditing
│   │   ├── pdf_extractor.py     # PyMuPDF-based PDF extraction
│   │   ├── text_cleaner.py      # Resume text normalisation
│   │   ├── truth_check.py       # Credibility & metrics auditing
│   │   └── supabase_client.py   # Supabase client (no-op if unconfigured)
│   ├── data/
│   │   └── ats_knowledge_base.json  # 10 synthetic RAG knowledge chunks
│   └── tests/
│       ├── test_analyzer.py     # 14 scoring & extraction tests
│       ├── test_rag_api.py      # 7 RAG endpoint tests
│       ├── test_rag_retrieval.py# 9 retrieval tests
│       └── test_hf_provider.py  # 6 mocked HF provider tests
└── frontend/
    ├── index.html               # Single-page UI
    ├── app.js                   # API client, score rendering, RAG display
    └── style.css                # Styling
```

---

## 🔒 Security & Privacy

- `backend/.env` is excluded by `.gitignore` — never committed.
- Resume text is processed in-memory and never written to disk unless the PDF upload endpoint is used.
- The application tracker uses SQLite locally by default; no data leaves your machine.
- Row-Level Security (RLS) policies are provided in `supabase_schema.sql` for optional cloud deployment.

---

## 📄 License

MIT License — see [LICENSE](LICENSE).

---

## 🗒️ Changelog

| Version | Notes |
|---------|-------|
| v0.1.0 | Initial portfolio release — keyword scoring, RAG advice, optional local LLM |
