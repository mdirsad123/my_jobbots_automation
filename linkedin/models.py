"""JobBots tables. Created by linkedin.db.init_db()."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean, Date, DateTime, Index, Integer, String, Text, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from linkedin.db import Base


class LinkedInJob(Base):
    """One scraped post. job_hashkey is unique, so a repeated post is stored once."""

    __tablename__ = "linkedin_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_hashkey: Mapped[str] = mapped_column(String(255), unique=True)
    first_seen_date: Mapped[date] = mapped_column(Date, index=True)
    last_seen_date: Mapped[date] = mapped_column(Date)
    source: Mapped[str | None] = mapped_column(String(50))
    title: Mapped[str | None] = mapped_column(Text)
    target_role: Mapped[str | None] = mapped_column(Text)
    company: Mapped[str | None] = mapped_column(Text)
    post_date: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text)
    posted_by_url: Mapped[str | None] = mapped_column(Text)
    job_poster_by: Mapped[str | None] = mapped_column(Text)
    job_description: Mapped[str] = mapped_column(Text, default="")
    emails: Mapped[list] = mapped_column(JSONB, default=list)
    phone_numbers: Mapped[list] = mapped_column(JSONB, default=list)
    raw: Mapped[dict] = mapped_column(JSONB, default=dict)  # other scraper fields, unchanged
    # scraped -> grouped | excluded | filtered_out (removed by the scraper on a same-day rerun)
    status: Mapped[str] = mapped_column(String(20), default="scraped", index=True)
    group_role: Mapped[str | None] = mapped_column(String(40), index=True)
    group_reason: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())


class AIRun(Base):
    """One AI request and which provider answered it."""

    __tablename__ = "ai_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = mapped_column(String(32), index=True)
    run_date: Mapped[date | None] = mapped_column(Date, index=True)
    operation: Mapped[str] = mapped_column(String(40))
    role: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20))
    provider: Mapped[str | None] = mapped_column(String(40))
    model: Mapped[str | None] = mapped_column(String(120))
    attempts: Mapped[list] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CVMatch(Base):
    """Latest match score and reuse decision of one role folder on one day."""

    __tablename__ = "cv_matches"
    __table_args__ = (UniqueConstraint("run_date", "folder", name="uq_cv_matches_day_folder"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_date: Mapped[date] = mapped_column(Date, index=True)
    folder: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(40))
    jd_sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20))  # MATCHED | NOT_MATCHED
    cv_id: Mapped[str | None] = mapped_column(String(160))
    jd_match_score: Mapped[int | None] = mapped_column(Integer)
    ats_score: Mapped[int | None] = mapped_column(Integer)
    critical_missing: Mapped[list] = mapped_column(JSONB, default=list)
    reasons: Mapped[list] = mapped_column(JSONB, default=list)
    explanation: Mapped[str | None] = mapped_column(Text)
    reused: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CVPackage(Base):
    """Finished package (CV, e-mail reply, interview preparation) of one role folder."""

    __tablename__ = "cv_packages"
    __table_args__ = (UniqueConstraint("run_date", "folder", name="uq_cv_packages_day_folder"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_date: Mapped[date] = mapped_column(Date, index=True)
    folder: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(40))
    jd_sha256: Mapped[str] = mapped_column(String(64))
    origin: Mapped[str] = mapped_column(String(20))  # GENERATED | REUSED
    source_cv_id: Mapped[str | None] = mapped_column(String(160))
    provider: Mapped[str | None] = mapped_column(String(40))
    template: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RecruiterEmailSend(Base):
    """One e-mail that SMTP accepted. Drives the 30-day cross-role guard."""

    __tablename__ = "recruiter_email_send_log"
    __table_args__ = (
        UniqueConstraint("email", "role", "sent_at", name="uq_email_send"),
        Index("ix_email_send_lookup", "email", "sent_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320))  # lower case
    role: Mapped[str] = mapped_column(String(40))
    subject: Mapped[str | None] = mapped_column(Text)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
