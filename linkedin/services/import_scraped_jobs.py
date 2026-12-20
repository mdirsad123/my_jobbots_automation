"""Copy the scraper's daily JSON into PostgreSQL. The JSON stays as the backup.

    python -m linkedin.services.import_scraped_jobs                 # today
    python -m linkedin.services.import_scraped_jobs --date 2026-11-12
    python -m linkedin.services.import_scraped_jobs --all           # every file

Running it again changes nothing that was already imported.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert

from linkedin.db import PROJECT_ROOT, get_db_session, init_db
from linkedin.models import LinkedInJob
from utils.run_date import cli_date, resolve_run_date, validate_run_date

SCRAPE_DIR = PROJECT_ROOT / "linkedin" / "output" / "scarp"
COLUMNS = ("source", "title", "target_role", "company", "post_date", "url", "posted_by_url",
           "job_poster_by", "job_description")


def _clean(value):
    """PostgreSQL text cannot hold NUL characters."""
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, list):
        return [_clean(item) for item in value]
    if isinstance(value, dict):
        return {key: _clean(item) for key, item in value.items()}
    return value


def job_row(job: dict, day: date) -> dict | None:
    job = _clean(job)
    key = str(job.get("job_hashkey") or "").strip()
    if not key:
        return None
    row = {name: (None if job.get(name) is None else str(job[name])) for name in COLUMNS}
    row["job_description"] = row["job_description"] or ""
    emails = job.get("emails") or ([job["email"]] if job.get("email") else [])
    return {
        **row,
        "job_hashkey": key,
        "first_seen_date": day,
        "last_seen_date": day,
        "emails": list(emails) if isinstance(emails, list) else [str(emails)],
        "phone_numbers": job.get("phone_numbers") or [],
        "raw": {k: v for k, v in job.items()
                if k not in {*COLUMNS, "job_hashkey", "emails", "phone_numbers"}},
        "status": "scraped",
    }


def import_file(path: Path) -> dict[str, int]:
    day = date.fromisoformat(validate_run_date(path.stem))
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list in {path}")
    rows: dict[str, dict] = {}
    for job in data:
        row = job_row(job, day) if isinstance(job, dict) else None
        if row:
            rows.setdefault(row["job_hashkey"], row)

    with get_db_session() as session:
        count = select(func.count()).select_from(LinkedInJob)
        before = session.scalar(count)
        values = list(rows.values())
        for start in range(0, len(values), 500):
            statement = insert(LinkedInJob).values(values[start:start + 500])
            session.execute(statement.on_conflict_do_update(
                index_elements=[LinkedInJob.job_hashkey],
                set_={
                    "first_seen_date": func.least(LinkedInJob.first_seen_date,
                                                  statement.excluded.first_seen_date),
                    "last_seen_date": func.greatest(LinkedInJob.last_seen_date,
                                                    statement.excluded.last_seen_date),
                },
            ))
        # The scraper re-filters its file on a same-day rerun: follow it.
        same_day = LinkedInJob.first_seen_date == day
        listed = LinkedInJob.job_hashkey.in_(list(rows))
        session.execute(update(LinkedInJob).where(same_day, LinkedInJob.status == "scraped", ~listed)
                        .values(status="filtered_out"))
        session.execute(update(LinkedInJob).where(same_day, LinkedInJob.status == "filtered_out", listed)
                        .values(status="scraped"))
        new = session.scalar(count) - before
    print(f"[import] {path.name}: {len(data)} in file, {new} new, {len(rows) - new} already stored", flush=True)
    return {"in_file": len(data), "new": new}


def main(run_date: str | None = None, import_all: bool = False) -> int:
    """Return the number of new jobs."""
    init_db()
    if import_all:
        files = sorted(SCRAPE_DIR.glob("????-??-??.json"))
    else:
        files = [SCRAPE_DIR / f"{resolve_run_date(run_date)}.json"]
    missing = [path for path in files if not path.is_file()]
    if missing or not files:
        raise FileNotFoundError(f"Scraper JSON not found: {missing[0] if missing else SCRAPE_DIR}")
    return sum(import_file(path)["new"] for path in files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", type=cli_date)
    parser.add_argument("--all", action="store_true")
    options = parser.parse_args()
    print(f"New jobs stored: {main(options.date, options.all)}")
