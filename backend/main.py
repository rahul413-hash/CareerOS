import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from routers import (
    analyze_router,
    auth_router,
    feedback_router,
    health_router,
    rag_advisor_router,
    tracker_router,
    uploads_router,
)
from services.rag_storage import init_rag_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan event handler: ensures database tables are initialized on startup."""
    init_db()
    init_rag_db()
    yield


# Initialize tables on module load
init_db()
init_rag_db()

app = FastAPI(
    title="CareerOS Backend API",
    description=(
        "FastAPI backend for CareerOS: ATS Resume Analyzer, PyMuPDF Document Extraction, "
        "Job Tracker, and Authentication services."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# =====================================================================
# CORS Configuration for Local Frontend Development
# =====================================================================
allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    origins = [o.strip() for o in allowed_origins_env.split(",") if o.strip()]
else:
    origins = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8000",
        "http://localhost:8080",
        "http://localhost:5500",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:8080",
        "http://127.0.0.1:5500",
        "null",  # Supports opening static HTML files directly via file://
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================================
# Routers Registration
# =====================================================================
# Root health-check endpoint at / and /health
app.include_router(health_router)

# Feature routers
app.include_router(analyze_router)
app.include_router(uploads_router)
app.include_router(tracker_router)
app.include_router(feedback_router)
app.include_router(auth_router)
app.include_router(rag_advisor_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
