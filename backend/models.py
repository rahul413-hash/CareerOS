import json
from datetime import UTC, datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

from database import Base


class Profile(Base):
    """User profile table synced with Supabase auth."""
    __tablename__ = "profiles"

    id = Column(String(36), primary_key=True, index=True)  # UUID string
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=True)
    allow_history = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))


class Analysis(Base):
    """Stores ATS resume analysis runs."""
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(36), nullable=True, index=True)  # Supabase auth.users UUID
    target_ats = Column(String(50), default="General", index=True)
    match_score = Column(Integer, nullable=False)
    summary = Column(Text, nullable=True)
    platform_tip = Column(Text, nullable=True)
    matched_keywords_json = Column(Text, default="[]")
    missing_keywords_json = Column(Text, default="[]")
    recommendations_json = Column(Text, default="[]")
    # Privacy safeguard: NULL unless user explicitly opts in / enables history
    resume_text = Column(Text, nullable=True, default=None)
    job_description = Column(Text, nullable=True, default=None)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))

    @property
    def platform(self) -> str:
        return self.target_ats

    @platform.setter
    def platform(self, value: str) -> None:
        self.target_ats = value

    @property
    def score(self) -> int:
        return self.match_score

    @score.setter
    def score(self, value: int) -> None:
        self.match_score = value

    @property
    def matched_keywords(self) -> list:
        return json.loads(self.matched_keywords_json or "[]")

    @matched_keywords.setter
    def matched_keywords(self, value: list) -> None:
        self.matched_keywords_json = json.dumps(value)

    @property
    def missing_keywords(self) -> list:
        return json.loads(self.missing_keywords_json or "[]")

    @missing_keywords.setter
    def missing_keywords(self, value: list) -> None:
        self.missing_keywords_json = json.dumps(value)

    @property
    def recommendations(self) -> list:
        return json.loads(self.recommendations_json or "[]")

    @recommendations.setter
    def recommendations(self, value: list) -> None:
        self.recommendations_json = json.dumps(value)


class Application(Base):
    """Job application tracker item."""
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(36), nullable=True, index=True)
    company = Column(String(150), nullable=False, index=True)
    role = Column(String(150), nullable=False)
    status = Column(String(50), default="Applied", index=True)  # Saved, Applied, Interview, Offer, Rejected
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))


class Feedback(Base):
    """User feedback submitted after an ATS analysis."""
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(36), nullable=True, index=True)
    rating = Column(String(20), nullable=False)
    comment = Column(String(600), nullable=True)
    platform = Column(String(50), nullable=True)
    score = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))


class ResumeFile(Base):
    """Metadata for uploaded resume documents stored in Supabase storage."""
    __tablename__ = "resume_files"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(36), nullable=True, index=True)
    file_name = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False)
    storage_path = Column(String(500), nullable=False)
    mime_type = Column(String(100), default="application/pdf", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))


# Backward compatibility aliases
AnalysisRecord = Analysis
JobApplication = Application
User = Profile
