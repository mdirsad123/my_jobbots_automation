"""Recruiter e-mail history in PostgreSQL (used by manual_email_sender).

Same record shape as the former email_send_history.json, so the sender's
30-day cross-role rule is unchanged. Any database error stops the sending.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Iterator

from sqlalchemy import select, text

from linkedin.db import check_db, get_db_session, get_engine, init_db
from linkedin.models import RecruiterEmailSend

_SENDER_LOCK = 730_530_001  # any constant, unique inside this database


def load_history(days: int) -> dict:
    check_db()
    init_db()
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with get_db_session() as session:
        rows = session.scalars(select(RecruiterEmailSend).where(RecruiterEmailSend.sent_at >= since)
                               .order_by(RecruiterEmailSend.sent_at)).all()
        return {"version": 1, "records": [
            {"email": row.email, "role": row.role, "subject": row.subject or "",
             "sent_at": row.sent_at.astimezone(timezone.utc).isoformat(), "status": "sent"}
            for row in rows
        ]}


def record_send(email: str, role: str, subject: str, sent_at: datetime | None = None) -> None:
    with get_db_session() as session:
        session.add(RecruiterEmailSend(email=email.strip().casefold(), role=role.strip(), subject=subject.strip(),
                                       sent_at=sent_at or datetime.now(timezone.utc)))


def check_can_record() -> None:
    """Try the history table before the first e-mail goes out; nothing is kept."""
    with get_db_session() as session:
        session.add(RecruiterEmailSend(email="check", role="check", sent_at=datetime.now(timezone.utc)))
        session.flush()
        session.rollback()


@contextmanager
def single_sender() -> Iterator[None]:
    """Only one process may send at a time, so two runs cannot e-mail the same recruiter twice."""
    check_db()
    with get_engine().connect() as connection:
        if not connection.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": _SENDER_LOCK}):
            raise RuntimeError("Another e-mail run is in progress. Nothing was sent by this one.")
        connection.commit()  # the lock belongs to the session, not the transaction
        try:
            yield
        finally:
            connection.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": _SENDER_LOCK})
            connection.commit()
