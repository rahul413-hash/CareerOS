from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ==========================================
# Health Check Schema
# ==========================================
class HealthResponse(BaseModel):
    status: str = Field(..., example="healthy")
    service: str = Field("CareerOS Backend", example="CareerOS Backend")
    version: str = Field("1.0.0", example="1.0.0")
    timestamp: datetime


# ==========================================
# Profile & Authentication Schemas
# ==========================================
class UserRegisterRequest(BaseModel):
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", description="Valid email address")
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str | None = None
    allow_history: bool = False


class UserLoginRequest(BaseModel):
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", description="Valid email address")
    password: str


class ProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str | None = None
    allow_history: bool = False
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = None
    allow_history: bool | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: ProfileResponse


UserResponse = ProfileResponse


# ==========================================
# ATS Analysis Schemas
# ==========================================
class ATSFeedbackDetail(BaseModel):
    platform: str = Field(..., description="Target ATS platform name")
    platform_tip: str = Field(..., description="Formatting advice for target ATS")
    summary: str = Field(..., description="High-level match summary")
    recommendations: list[str] = Field(default_factory=list, description="Actionable recommendations")


class AnalyzeRequest(BaseModel):
    resume_text: str = Field(..., min_length=1, description="Full resume plain text")
    job_description: str = Field(..., min_length=1, description="Job posting description")
    target_ats: str | None = Field("General", description="Target ATS: Workday, Taleo, Greenhouse, Lever, iCIMS, SuccessFactors, General")
    platform: str | None = Field(None, description="Optional alias for target_ats")
    save_record: bool = Field(True, description="Whether to persist this analysis record")
    # PRIVACY SAFEGUARD: Do not save resume text unless explicitly opted-in
    save_history: bool = Field(False, description="Explicit consent: only store resume text if enabled by user")
    user_id: str | None = Field(None, description="Optional Supabase auth user UUID")

    def get_target_ats(self) -> str:
        return (self.target_ats or self.platform or "General").strip()


class AnalyzeResponse(BaseModel):
    match_score: int = Field(..., ge=0, le=100, description="ATS match score between 0 and 100")
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    ats_feedback: ATSFeedbackDetail
    history_saved: bool = Field(False, description="Indicates if resume text was persisted")
    score: int | None = None


AnalysisRequest = AnalyzeRequest
AnalysisResult = AnalyzeResponse


class AnalysisRecordResponse(BaseModel):
    id: int
    user_id: str | None = None
    platform: str
    score: int
    summary: str | None = None
    matched_keywords: list[str]
    missing_keywords: list[str]
    recommendations: list[str]
    resume_text: str | None = Field(None, description="Stored resume text, or null if history was not enabled")
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# Feedback Schemas
# ==========================================
class FeedbackCreate(BaseModel):
    rating: str = Field(..., description="Rating identifier (e.g. '1' to '5' or thumbs)")
    comment: str | None = Field(None, max_length=600)
    platform: str | None = None
    score: int | None = None
    user_id: str | None = None


class FeedbackResponse(BaseModel):
    id: int
    user_id: str | None = None
    rating: str
    comment: str | None = None
    platform: str | None = None
    score: int | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# Job Tracker Schemas
# ==========================================
class JobApplicationCreate(BaseModel):
    company: str = Field(..., min_length=1, max_length=150)
    role: str = Field(..., min_length=1, max_length=150)
    status: str | None = Field("Applied", description="Saved, Applied, Interview, Offer, Rejected")
    notes: str | None = None
    user_id: str | None = None


class JobApplicationUpdate(BaseModel):
    company: str | None = Field(None, max_length=150)
    role: str | None = Field(None, max_length=150)
    status: str | None = Field(None, description="Saved, Applied, Interview, Offer, Rejected")
    notes: str | None = None


class JobApplicationResponse(BaseModel):
    id: int
    user_id: str | None = None
    company: str
    role: str
    status: str
    notes: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# Resume File Schemas
# ==========================================
class ResumeFileResponse(BaseModel):
    id: int
    user_id: str | None = None
    file_name: str
    file_size: int
    storage_path: str
    mime_type: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# RAG Knowledge Base & Advisor Schemas
# ==========================================
KNOWN_ATS_PLATFORMS: set[str] = {
    "workday",
    "taleo",
    "greenhouse",
    "lever",
    "icims",
    "successfactors",
    "general",
}


class RAGSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000, description="Search query keywords")
    target_ats: str | None = Field("General", description="Optional target ATS platform filter")
    top_k: int = Field(default=4, ge=1, le=10, description="Maximum number of relevant chunks to retrieve")

    @model_validator(mode="after")
    def validate_search(self) -> RAGSearchRequest:
        if not self.query or not self.query.strip():
            raise ValueError("query cannot be empty or whitespace only")
        self.query = self.query.strip()
        if self.target_ats:
            norm_ats = self.target_ats.strip().lower()
            self.target_ats = self.target_ats.strip() if norm_ats in KNOWN_ATS_PLATFORMS else "General"
        else:
            self.target_ats = "General"
        return self


class RAGChunkResponse(BaseModel):
    chunk_id: str = Field(..., description="Unique chunk identifier")
    title: str = Field(..., description="Title of the guidance chunk")
    category: str = Field(..., description="Knowledge domain category")
    target_ats: str = Field("General", description="Target ATS platform")
    content: str = Field(..., description="Full text guidance content")
    relevance_rank: int = Field(..., ge=1, description="BM25 search relevance rank order (1 = highest)")
    relevance_score: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Normalized 0-100 heuristic match confidence score (not a probability)",
    )


class RAGSearchResponse(BaseModel):
    query: str
    total_found: int
    chunks: list[RAGChunkResponse]


class RAGAdviceItem(BaseModel):
    category: str
    recommendation: str
    cited_chunk_id: str
    chunk_quote_or_paraphrase: str
    user_input_trigger: str


class RAGAdviseRequest(BaseModel):
    resume_text: str = Field(..., min_length=1, max_length=100000, description="Full resume plain text")
    job_description: str = Field(..., min_length=1, max_length=100000, description="Job posting description plain text")
    target_ats: str | None = Field("General", description="Target ATS platform")
    top_k: int = Field(default=4, ge=1, le=10, description="Maximum number of relevant chunks to retrieve")

    @model_validator(mode="after")
    def validate_advise_request(self) -> RAGAdviseRequest:
        clean_resume = self.resume_text.strip()
        clean_job = self.job_description.strip()

        if not clean_resume:
            raise ValueError("resume_text cannot be empty or whitespace only")
        if not clean_job:
            raise ValueError("job_description cannot be empty or whitespace only")
        if clean_resume.lower() == clean_job.lower():
            raise ValueError("resume_text and job_description cannot be identical")

        self.resume_text = clean_resume
        self.job_description = clean_job

        if self.target_ats:
            norm_ats = self.target_ats.strip().lower()
            self.target_ats = self.target_ats.strip() if norm_ats in KNOWN_ATS_PLATFORMS else "General"
        else:
            self.target_ats = "General"

        return self


class RAGAdviseResponse(BaseModel):
    match_score: int
    matched_keywords: list[str]
    missing_keywords: list[str]
    retrieved_chunks: list[RAGChunkResponse]
    grounded_guidance: list[RAGAdviceItem]
    grounding_metadata: dict[str, Any]

