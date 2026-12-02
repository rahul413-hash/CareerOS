
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Analysis, Profile
from schemas import (
    AnalysisRecordResponse,
    AnalyzeRequest,
    AnalyzeResponse,
    ATSFeedbackDetail,
)
from services.ats_rules import generate_ats_feedback
from services.match_engine import run_match
from services.supabase_client import verify_supabase_user

router = APIRouter(prefix="/api", tags=["ATS Analyzer"])


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="Analyze resume against job description",
    description=(
        "Extracts keywords, compares them locally without external AI APIs, and returns "
        "match_score, matched_keywords, missing_keywords, and ATS feedback. "
        "Resume text is NOT persisted unless the user explicitly enables history."
    )
)
@router.post(
    "/analyzer/analyze",
    response_model=AnalyzeResponse,
    include_in_schema=False,
    summary="Analyze resume against job description (alias)"
)
def analyze_resume(
    payload: AnalyzeRequest,
    authorization: str | None = Header(None),
    db: Session = Depends(get_db)
) -> AnalyzeResponse:
    target_ats = payload.get_target_ats()

    # 1. Resolve user ID from auth header or payload
    user_id = payload.user_id
    allow_history_from_profile = False

    if authorization:
        auth_user = verify_supabase_user(authorization)
        if auth_user:
            user_id = auth_user["id"]

    if user_id:
        profile = db.query(Profile).filter(Profile.id == user_id).first()
        if profile and profile.allow_history:
            allow_history_from_profile = True

    # 2. Run local keyword match engine (zero external AI API calls)
    match_result = run_match(
        resume_text=payload.resume_text,
        job_description=payload.job_description
    )

    score = match_result["score"]
    matched = match_result["matched_keywords"]
    missing = match_result["missing_keywords"]

    # 3. Generate ATS-specific feedback & tips
    feedback = generate_ats_feedback(
        target_ats=target_ats,
        match_score=score,
        matched_keywords=matched,
        missing_keywords=missing,
        resume_text=payload.resume_text
    )

    # 4. PRIVACY CHECK: Do not save resume text unless explicitly enabled
    should_save_history = payload.save_history or allow_history_from_profile
    resume_text_to_save = payload.resume_text if should_save_history else None

    # 5. Optional DB persistence
    if payload.save_record:
        record = Analysis(
            user_id=user_id,
            target_ats=target_ats,
            match_score=score,
            summary=feedback["summary"],
            platform_tip=feedback["platform_tip"],
            resume_text=resume_text_to_save,
            job_description=payload.job_description if should_save_history else None,
        )
        record.matched_keywords = matched
        record.missing_keywords = missing
        record.recommendations = feedback["recommendations"]

        db.add(record)
        db.commit()
        db.refresh(record)

    return AnalyzeResponse(
        match_score=score,
        matched_keywords=matched,
        missing_keywords=missing,
        ats_feedback=ATSFeedbackDetail(**feedback),
        history_saved=should_save_history,
        score=score,
    )


@router.get(
    "/analyzer/history",
    response_model=list[AnalysisRecordResponse],
    summary="Get recent analysis history",
    description="Retrieve previously saved ATS analyses."
)
@router.get(
    "/analyses",
    response_model=list[AnalysisRecordResponse],
    include_in_schema=False,
    summary="Get recent analysis history (alias)"
)
def get_analysis_history(
    limit: int = 20,
    authorization: str | None = Header(None),
    db: Session = Depends(get_db)
) -> list[Analysis]:
    query = db.query(Analysis)
    if authorization:
        auth_user = verify_supabase_user(authorization)
        if auth_user:
            query = query.filter(Analysis.user_id == auth_user["id"])

    return query.order_by(Analysis.created_at.desc()).limit(limit).all()


@router.get(
    "/analyzer/history/{record_id}",
    response_model=AnalysisRecordResponse,
    summary="Get analysis by ID",
    description="Retrieve a specific ATS analysis record."
)
@router.get(
    "/analyses/{record_id}",
    response_model=AnalysisRecordResponse,
    include_in_schema=False,
    summary="Get analysis by ID (alias)"
)
def get_analysis_record(
    record_id: int,
    db: Session = Depends(get_db)
) -> Analysis:
    record = db.query(Analysis).filter(Analysis.id == record_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis record with ID {record_id} not found."
        )
    return record
