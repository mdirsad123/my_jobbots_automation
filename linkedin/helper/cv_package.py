"""The files of one CV package: names, writing, completeness, database row."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from sqlalchemy import select

from linkedin.db import get_db_session
from linkedin.helper.common import SPECIFIC_DIR, cv_markdown_path, replace_row, write_text
from linkedin.models import CVPackage

_SRC = str(SPECIFIC_DIR / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)


def email_path(folder: Path, run_date: str) -> Path:
    return folder / f"jd_email_reply_{run_date}.txt"


def interview_path(folder: Path, role: str, run_date: str) -> Path:
    return folder / f"interview_prep_{role}_{run_date}.md"


def package_files(folder: Path, role: str, run_date: str) -> list[Path]:
    markdown = cv_markdown_path(folder, role)
    return [markdown, markdown.with_suffix(".pdf"), markdown.with_suffix(".docx"), email_path(folder, run_date)]


def is_current(folder: Path, role: str, run_date: str, jd_sha256: str) -> bool:
    """A complete package for exactly this JD already exists."""
    if not all(path.is_file() and path.stat().st_size for path in package_files(folder, role, run_date)):
        return False
    with get_db_session() as session:
        return session.scalar(select(CVPackage.id).where(
            CVPackage.run_date == date.fromisoformat(run_date), CVPackage.folder == folder.name,
            CVPackage.jd_sha256 == jd_sha256)) is not None


def save_package(folder: Path, role: str, run_date: str, *, cv: str, email: str, interview: str | None,
                 jd_sha256: str, origin: str, source_cv_id: str | None = None, provider: str | None = None) -> None:
    """Write the texts, build PDF and DOCX in the .env template, then record the package."""
    from build_cvs import build_cv, cv_template

    template = cv_template()  # a wrong .env value must fail before any file is written
    write_text(cv_markdown_path(folder, role), cv)
    write_text(email_path(folder, run_date), email)
    if interview:
        write_text(interview_path(folder, role, run_date), interview)
    build_cv(cv_markdown_path(folder, role), template)
    replace_row(CVPackage, run_date, folder.name, role=role, jd_sha256=jd_sha256, origin=origin,
                source_cv_id=source_cv_id, provider=provider, template=template)
