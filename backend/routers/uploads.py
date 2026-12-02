import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from database import get_db
from models import Analysis, Profile, ResumeFile
from schemas import (
    AnalyzeResponse,
    ATSFeedbackDetail,
)
from services.ats_rules import generate_ats_feedback
from services.match_engine import run_match
from services.pdf_extractor import PDFExtractionError, extract_text_from_pdf
from services.supabase_client import get_supabase_client, verify_supabase_user

router = APIRouter(prefix="/api", tags=["Resume Uploads"])


@router.post(
    "/analyze-upload",
    response_model=AnalyzeResponse,
    summary="Analyze uploaded PDF resume against job description",
    description=(
        "Accepts a PDF resume file upload, extracts selectable text using PyMuPDF, "
        "and returns the ATS match report. Resume text is not saved unless save_history is True."
    )
)
@router.post(
    "/uploads/resume",
    response_model=AnalyzeResponse,
    include_in_schema=False,
    summary="Analyze uploaded PDF resume (alias)"
)
async def upload_and_analyze_resume(
    file: UploadFile = File(..., description="PDF resume file"),
    job_description: str = Form(..., min_length=1, description="Job description text"),
    target_ats: str | None = Form("General", description="Target ATS platform"),
    save_record: bool = Form(True, description="Whether to persist this analysis record"),
    # PRIVACY SAFEGUARD: Only save resume text if user explicitly consents
    save_history: bool = Form(False, description="Consent to store resume text"),
    user_id: str | None = Form(None, description="Supabase user UUID"),
    authorization: str | None = Header(None),
    db: Session = Depends(get_db)
) -> AnalyzeResponse:
    # 1. Resolve user ID and history permissions
    allow_history_from_profile = False
    if authorization:
        auth_user = verify_supabase_user(authorization)
        if auth_user:
            user_id = auth_user["id"]

    if user_id:
        profile = db.query(Profile).filter(Profile.id == user_id).first()
        if profile and profile.allow_history:
            allow_history_from_profile = True

    should_save_history = save_history or allow_history_from_profile

    # 2. Validate file format
    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()
    if not (filename.endswith(".pdf") or "pdf" in content_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. The uploaded file must be a PDF document (.pdf)."
        )

    # 3. Read bytes and extract text with PyMuPDF
    try:
        file_bytes = await file.read()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read uploaded file: {exc!s}"
        )

    try:
        resume_text = extract_text_from_pdf(file_bytes)
    except PDFExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )

    # 4. Optional: Upload file to Supabase Storage if user authenticated and consent given
    storage_path = f"resumes/{user_id or 'anon'}/{uuid.uuid4().hex}_{filename}"
    supabase = get_supabase_client()
    if supabase and should_save_history and user_id:
        try:
            supabase.storage.from_("resumes").upload(storage_path, file_bytes)
        except Exception:
            pass  # Non-blocking for match report

    # 5. Execute keyword match and ATS feedback
    platform = (target_ats or "General").strip()
    match_result = run_match(
        resume_text=resume_text,
        job_description=job_description
    )

    score = match_result["score"]
    matched = match_result["matched_keywords"]
    missing = match_result["missing_keywords"]

    feedback = generate_ats_feedback(
        target_ats=platform,
        match_score=score,
        matched_keywords=matched,
        missing_keywords=missing,
        resume_text=resume_text
    )

    # 6. DB Persistence respecting privacy consent
    if save_record:
        record = Analysis(
            user_id=user_id,
            target_ats=platform,
            match_score=score,
            summary=feedback["summary"],
            platform_tip=feedback["platform_tip"],
            resume_text=resume_text if should_save_history else None,
            job_description=job_description if should_save_history else None,
        )
        record.matched_keywords = matched
        record.missing_keywords = missing
        record.recommendations = feedback["recommendations"]

        db.add(record)

        # Track file metadata if user is saving files
        if should_save_history:
            resume_file_rec = ResumeFile(
                user_id=user_id,
                file_name=file.filename or "resume.pdf",
                file_size=len(file_bytes),
                storage_path=storage_path,
                mime_type="application/pdf"
            )
            db.add(resume_file_rec)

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
