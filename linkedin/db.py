"""PostgreSQL connection for JobBots (container jobbots_postgres, see docker-services/).

All settings come from the root .env: POSTGRES_USER, POSTGRES_PASSWORD,
POSTGRES_DB, POSTGRES_HOST, POSTGRES_PORT.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Iterator

from dotenv import load_dotenv
from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


class Base(DeclarativeBase):
    pass


def database_url() -> URL:
    password = os.getenv("POSTGRES_PASSWORD", "").strip()
    if not password:
        raise RuntimeError(f"POSTGRES_PASSWORD is not set in {PROJECT_ROOT / '.env'}")
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "jobbots").strip(),
        password=password,
        host=os.getenv("POSTGRES_HOST", "127.0.0.1").strip(),
        port=int(os.getenv("POSTGRES_PORT", "5433")),
        database=os.getenv("POSTGRES_DB", "jobbots_db").strip(),
    )


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(database_url(), pool_pre_ping=True, connect_args={"connect_timeout": 5})


def init_db() -> None:
    """Create missing tables. Safe to call on every start."""
    from linkedin import models  # noqa: F401 - registers the tables

    Base.metadata.create_all(get_engine())


@contextmanager
def get_db_session() -> Iterator[Session]:
    """One transaction: commit on success, roll back on any error."""
    session = Session(get_engine(), expire_on_commit=False)
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def check_db() -> None:
    """Raise a readable error when PostgreSQL is not reachable."""
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise RuntimeError(
            "PostgreSQL is not reachable. Start it with docker-services\\start_services.bat "
            f"({type(exc).__name__})."
        ) from exc
