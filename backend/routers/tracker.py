
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import JobApplication
from schemas import (
    JobApplicationCreate,
    JobApplicationResponse,
    JobApplicationUpdate,
)

router = APIRouter(prefix="/api", tags=["Job Tracker"])


@router.get(
    "/tracker",
    response_model=list[JobApplicationResponse],
    summary="List tracked job applications"
)
@router.get(
    "/jobs",
    response_model=list[JobApplicationResponse],
    include_in_schema=False,
    summary="List tracked job applications (alias)"
)
def list_applications(
    db: Session = Depends(get_db)
) -> list[JobApplication]:
    return (
        db.query(JobApplication)
        .order_by(JobApplication.updated_at.desc())
        .all()
    )


@router.post(
    "/tracker",
    response_model=JobApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new tracked job application"
)
@router.post(
    "/jobs",
    response_model=JobApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
    summary="Create job application (alias)"
)
def create_application(
    payload: JobApplicationCreate,
    db: Session = Depends(get_db)
) -> JobApplication:
    job = JobApplication(
        company=payload.company,
        role=payload.role,
        status=payload.status or "Applied",
        notes=payload.notes
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.patch(
    "/tracker/{job_id}",
    response_model=JobApplicationResponse,
    summary="Update a job application status or notes"
)
@router.patch(
    "/jobs/{job_id}",
    response_model=JobApplicationResponse,
    include_in_schema=False,
    summary="Update a job application (alias)"
)
def update_application(
    job_id: int,
    payload: JobApplicationUpdate,
    db: Session = Depends(get_db)
) -> JobApplication:
    job = db.query(JobApplication).filter(JobApplication.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job application with ID {job_id} not found."
        )

    if payload.company is not None:
        job.company = payload.company
    if payload.role is not None:
        job.role = payload.role
    if payload.status is not None:
        job.status = payload.status
    if payload.notes is not None:
        job.notes = payload.notes

    db.commit()
    db.refresh(job)
    return job


@router.delete(
    "/tracker/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a tracked job application"
)
@router.delete(
    "/jobs/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    include_in_schema=False,
    summary="Delete a tracked job application (alias)"
)
def delete_application(
    job_id: int,
    db: Session = Depends(get_db)
) -> None:
    job = db.query(JobApplication).filter(JobApplication.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job application with ID {job_id} not found."
        )

    db.delete(job)
    db.commit()

