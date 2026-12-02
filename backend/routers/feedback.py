
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from database import get_db
from models import Feedback
from schemas import FeedbackCreate, FeedbackResponse

router = APIRouter(prefix="/api/feedback", tags=["Feedback"])


@router.post(
    "",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit user feedback",
    description="Save user ratings and qualitative feedback regarding ATS match scoring."
)
def submit_feedback(
    payload: FeedbackCreate,
    db: Session = Depends(get_db)
) -> Feedback:
    feedback_record = Feedback(
        rating=payload.rating,
        comment=payload.comment,
        platform=payload.platform,
        score=payload.score
    )
    db.add(feedback_record)
    db.commit()
    db.refresh(feedback_record)
    return feedback_record


@router.get(
    "",
    response_model=list[FeedbackResponse],
    summary="List submitted feedback",
    description="Retrieve all submitted feedback entries."
)
def list_feedback(
    limit: int = 50,
    db: Session = Depends(get_db)
) -> list[Feedback]:
    return (
        db.query(Feedback)
        .order_by(Feedback.created_at.desc())
        .limit(limit)
        .all()
    )
