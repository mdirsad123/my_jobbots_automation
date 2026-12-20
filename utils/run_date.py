"""
utils/run_date.py
================

The one place that decides which day a JobBot operation works on.

    run_date = resolve_run_date(value)   # None -> today's IST date

Rules
-----
* ``None`` (not supplied) -> today's Asia/Kolkata date.
* Anything supplied must be exactly YYYY-MM-DD, a real calendar date and not
  in the future. The strict format also rules out path traversal.
* An empty string is rejected, not treated as "today": it usually means a
  broken n8n expression, and must not silently switch the run to another day.

Resolve ONCE at the entry point (endpoint / CLI / service) and pass the string
on, so an operation that crosses midnight keeps its date.

run_date selects jobs and files only. Real timestamps (SMTP sends, recruiter
history lookback, log times) always use the actual clock, never run_date.
"""

from __future__ import annotations

import argparse
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Sequence

# India has no DST, so a fixed offset equals Asia/Kolkata without needing tzdata.
IST = timezone(timedelta(hours=5, minutes=30))

PROJECT_ROOT = Path(__file__).resolve().parents[1]

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def now_ist() -> datetime:
    return datetime.now(IST)


def today_ist() -> str:
    """Today's date as YYYY-MM-DD in India Standard Time."""
    return now_ist().strftime("%Y-%m-%d")


def validate_run_date(value: str) -> str:
    """Return ``value`` unchanged when it is a valid, non-future YYYY-MM-DD date."""
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise ValueError(f"Invalid date {value!r}. Expected YYYY-MM-DD, for example 2026-11-30.")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"Invalid calendar date {value!r}: {exc}.") from exc
    today = today_ist()
    if value > today:  # ISO dates sort chronologically
        raise ValueError(f"Run date {value} is in the future (today in IST is {today}).")
    return value


def resolve_run_date(value: str | None = None) -> str:
    """Validate a supplied date; ``None`` means today's IST date."""
    return today_ist() if value is None else validate_run_date(value)


def resolve_date_aliases(date_folder: str | None = None, run_date: str | None = None) -> str:
    """Resolve two names for the same date; supplying two different dates is an error."""
    supplied = {validate_run_date(value) for value in (date_folder, run_date) if value is not None}
    if len(supplied) > 1:
        raise ValueError(
            f"Conflicting dates supplied: {date_folder} and {run_date}. Send one date only."
        )
    return resolve_run_date(next(iter(supplied), None))


def daily_company_folder(run_date: str, project_root: Path | str = PROJECT_ROOT) -> Path:
    """<project>/job_profile/specific/company/<run_date>"""
    return Path(project_root) / "job_profile" / "specific" / "company" / validate_run_date(run_date)


# ---------------------------------------------------------------------------
# CLI helpers (never used by FastAPI)
# ---------------------------------------------------------------------------

def cli_date(value: str) -> str:
    """argparse ``type=`` that keeps the helpful validation message."""
    try:
        return validate_run_date(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def parse_date_argument(argv: Sequence[str] | None = None, description: str | None = None) -> str | None:
    """CLI whose only option is ``--date``. Returns None when it is omitted."""
    parser = argparse.ArgumentParser(description=description, allow_abbrev=False)
    parser.add_argument("--date", type=cli_date, help="Run date YYYY-MM-DD (default: today IST)")
    return parser.parse_args(argv).date


def split_date_option(argv: Sequence[str]) -> tuple[str | None, list[str]]:
    """Take ``--date`` out of argv and leave the script's existing arguments untouched."""
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--date", type=cli_date)
    options, rest = parser.parse_known_args(list(argv))
    return options.date, rest
