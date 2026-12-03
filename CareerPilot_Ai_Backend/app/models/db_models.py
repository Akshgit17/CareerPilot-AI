import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    username: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    reports: Mapped[list["InterviewReport"]] = relationship(
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class BlacklistedToken(Base):
    __tablename__ = "blacklist_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token: Mapped[str] = mapped_column(String(512), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class InterviewReport(Base):
    __tablename__ = "interview_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    resume: Mapped[str] = mapped_column(Text, default="", nullable=False)
    self_description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    match_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    ats_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    retrieved_sources: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    technical_questions: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    behavioral_questions: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    skill_gaps: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    preparation_plan: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utcnow,
        onupdate=_utcnow,
        nullable=False,
    )

    owner: Mapped["User"] = relationship(back_populates="reports")
