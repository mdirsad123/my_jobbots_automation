"""Group one day's scraped jobs into the four roles.

    python -m linkedin.helper.ai_group_jobs [--date YYYY-MM-DD] [--force]

The AI only labels each job. Python removes duplicates, keeps every JD text unchanged and writes
company/<date>/<role>/<role>_jd.txt plus grouping_audit.json in the format the e-mail sender reads.
Labels are saved after every batch, so a stopped run continues where it ended.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter
from datetime import date

from sqlalchemy import select, update

from ai.errors import InputValidationError, OutputValidationError
from ai.provider_result import AIRequest
from ai.schemas import GROUP_JOBS_SCHEMA, ROLES
from ai.settings import OP_GROUP_JOBS
from linkedin.db import PROJECT_ROOT, get_db_session, init_db
from linkedin.helper.common import (
    PROMPT_DIR, ROLE_LABELS, day_folder, jd_path, prompt_sections, run_ai, sha256, write_text,
)
from linkedin.models import LinkedInJob
from utils.run_date import cli_date, resolve_run_date

RULES_FILE = PROJECT_ROOT / "linkedin" / "services" / "chatgpt_job_grouping_master_prompt.md"
JD_CHARS = 4000  # for classification only; the role file gets the full text
_EMAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+\-]*@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def grouping_settings() -> tuple[int, str]:
    """MAX_REQUIRED_YEARS and the market mode, from the same places as the ChatGPT grouping."""
    from linkedin.services.chatgpt_job_grouping import MAX_REQUIRED_YEARS, configured_market_mode

    return MAX_REQUIRED_YEARS, configured_market_mode()


def build_request(run_date: str, batch: dict[str, LinkedInJob], max_years: int, mode: str) -> AIRequest:
    rules = prompt_sections(RULES_FILE, "## 2. Apply the market-mode filter", "## 6. Contact and metadata rules")
    parts = [f"DATE={run_date}", f"MAX_REQUIRED_YEARS={max_years}", f"JOB_MARKET_MODE={mode}",
             f"JOBS={len(batch)}", ""]
    for job_id, job in batch.items():
        parts += [f"JOB_ID: {job_id}", f"TITLE: {job.title or ''}", f"COMPANY: {job.company or ''}", "TEXT:",
                  job.job_description[:JD_CHARS], "-----", ""]
    return AIRequest(
        operation=OP_GROUP_JOBS, schema_name="group_jobs", output_schema=GROUP_JOBS_SCHEMA,
        system_prompt=f"{rules}\n\n{(PROMPT_DIR / 'group_jobs.md').read_text(encoding='utf-8').strip()}",
        user_prompt="\n".join(parts), max_output_tokens=32000, effort="medium",
        log_context={"run_date": run_date, "jobs": len(batch)})


def check_assignments(data: dict, expected: set[str]) -> dict:
    counts = Counter(item["job_id"] for item in data["assignments"])
    problems = []
    if missing := sorted(expected - set(counts)):
        problems.append(f"JOB_IDs without an assignment: {', '.join(missing[:30])}")
    if unknown := sorted(set(counts) - expected):
        problems.append(f"unknown JOB_IDs: {', '.join(unknown[:30])}")
    if repeated := sorted(key for key, number in counts.items() if number > 1):
        problems.append(f"JOB_IDs assigned more than once: {', '.join(repeated[:30])}")
    if problems:
        raise OutputValidationError("group_jobs: not every job was assigned exactly once",
                                    details={"problems": problems})
    return data


def mark_duplicates(run_date: str) -> int:
    """The same text posted twice on one day is classified and written once."""
    day = date.fromisoformat(run_date)
    with get_db_session() as session:
        jobs = session.scalars(select(LinkedInJob).where(
            LinkedInJob.first_seen_date == day, LinkedInJob.status.in_(("scraped", "grouped", "excluded")))).all()
        first: dict[str, LinkedInJob] = {}
        duplicates = 0
        for job in sorted(jobs, key=lambda item: (item.status == "scraped", item.id)):
            if (job.group_reason or "").startswith("duplicate of "):
                continue  # a known copy must never become the original on a second run
            key = sha256(re.sub(r"\W+", " ", job.job_description.casefold()).strip())
            original = first.setdefault(key, job)
            if original is job or job.status != "scraped":
                continue
            original.emails = list(dict.fromkeys([*original.emails, *job.emails]))
            job.status, job.group_reason = "excluded", f"duplicate of {original.job_hashkey}"
            duplicates += 1
        return duplicates


def valid_emails(jobs: list[LinkedInJob]) -> list[str]:
    found: dict[str, str] = {}
    for job in jobs:
        for email in _EMAIL.findall(" ".join(str(item) for item in job.emails)):
            found.setdefault(email.casefold(), email)
    return list(found.values())


def profile_urls(jobs: list[LinkedInJob]) -> list[str]:
    urls = ((job.posted_by_url or "").split("?")[0].rstrip("/") for job in jobs)
    return list(dict.fromkeys(url for url in urls if url.startswith("https://") and "linkedin.com/" in url))


def role_file_text(role: str, jobs: list[LinkedInJob], mode: str) -> str:
    lines = [f"# Role Group: {ROLE_LABELS[role]}", f"# Market Mode: {mode}",
             f"# Emails: {', '.join(valid_emails(jobs))}".rstrip(),
             f"# postedbyurl: {', '.join(profile_urls(jobs))}".rstrip(),
             f"# Jobs included: {len(jobs)}", "=" * 70, ""]
    for number, job in enumerate(jobs, start=1):
        title = " ".join((job.title or ROLE_LABELS[role]).split())
        company = " ".join((job.company or "").split())
        lines.append(f"## Job {number}: {title}" + (f" | {company}" if company else ""))
        lines.append(f"Job reference: {job.job_hashkey}")
        for label, value in (("Country/Location", job.location), ("Apply URL", job.url),
                             ("Posted By", job.job_poster_by)):
            if value and value.strip().casefold() not in {"", "n/a", "na", "none", "null", "unknown"}:
                lines.append(f"{label}: {' '.join(value.split())}")
        # A header copied inside a post must not be read as our own header by the e-mail sender.
        body = re.sub(r"(?im)^([\s\-*]*)#(\s*(?:emails|postedbyurl|jobs included)\s*:)", r"\1\2", job.job_description)
        lines += ["", body.strip(), "", "-" * 70, ""]
    return "\n".join(lines)


def write_outputs(run_date: str, max_years: int, mode: str) -> dict:
    day = date.fromisoformat(run_date)
    with get_db_session() as session:
        jobs = session.scalars(select(LinkedInJob).where(LinkedInJob.first_seen_date == day)
                               .order_by(LinkedInJob.id)).all()
    groups = {role: [job for job in jobs if job.status == "grouped" and job.group_role == role] for role in ROLES}
    folder = day_folder(run_date)
    for role, members in groups.items():
        path = jd_path(folder / role, role)
        if members:
            write_text(path, role_file_text(role, members, mode))
        elif path.is_file():
            path.unlink()  # left over from an earlier grouping of this day
    reasons = Counter("duplicate" if (job.group_reason or "").startswith("duplicate of ")
                      else (job.group_reason or "").split(":")[0] for job in jobs if job.status == "excluded")
    audit = {
        "date": run_date, "job_market_mode": mode, "max_required_years": max_years, "source": "postgresql",
        "total_raw_records": len(jobs),
        "eligible_classified": sum(map(len, groups.values())),
        "excluded_counts": dict(reasons),
        "group_counts": {role: len(members) for role, members in groups.items()},
        "emitted_groups": [role for role in ROLES if groups[role]],
        "omitted_zero_groups": [role for role in ROLES if not groups[role]],
        "records": [{"job_hashkey": job.job_hashkey, "decision": job.status, "group": job.group_role,
                     "reason": job.group_reason} for job in jobs],
    }
    write_text(folder / "grouping_audit.json", json.dumps(audit, indent=2, ensure_ascii=False))
    return audit


def main(run_date: str | None = None, force: bool = False) -> dict:
    run_date = resolve_run_date(run_date)
    init_db()
    day = date.fromisoformat(run_date)
    max_years, mode = grouping_settings()
    with get_db_session() as session:
        if force:
            session.execute(update(LinkedInJob).where(LinkedInJob.first_seen_date == day,
                                                      LinkedInJob.status.in_(("grouped", "excluded")))
                            .values(status="scraped", group_role=None, group_reason=None, location=None))
        if session.scalar(select(LinkedInJob.id).where(LinkedInJob.first_seen_date == day).limit(1)) is None:
            raise InputValidationError(f"No new jobs in the database for {run_date}. Run the import first.")
    duplicates = mark_duplicates(run_date)

    with get_db_session() as session:
        waiting = session.scalars(select(LinkedInJob).where(
            LinkedInJob.first_seen_date == day, LinkedInJob.status == "scraped").order_by(LinkedInJob.id)).all()
    size = max(1, int(os.getenv("GROUP_JOBS_BATCH_SIZE", "60")))
    batches = [waiting[start:start + size] for start in range(0, len(waiting), size)]
    print(f"[group] {run_date}: {len(waiting)} jobs in {len(batches)} batch(es), {duplicates} duplicates", flush=True)
    for number, jobs in enumerate(batches, start=1):
        batch = {f"J{index:03d}": job for index, job in enumerate(jobs, start=1)}
        outcome = run_ai(build_request(run_date, batch, max_years, mode), run_date,
                         validator=lambda data, ids=set(batch): check_assignments(data, ids), force=force)
        with get_db_session() as session:
            for item in outcome["data"]["assignments"]:
                job = session.get(LinkedInJob, batch[item["job_id"]].id)
                role = item["category"] if item["category"] in ROLES else None
                job.status, job.group_role = ("grouped", role) if role else ("excluded", None)
                job.group_reason = item["reason"] if role else f"{item['category']}: {item['reason']}"
                job.location = item["location"].strip() or None
        print(f"[group] batch {number}/{len(batches)} saved", flush=True)

    audit = write_outputs(run_date, max_years, mode)
    print(f"[group] counts: {audit['group_counts']} excluded: {audit['excluded_counts']}", flush=True)
    return {key: value for key, value in audit.items() if key != "records"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", type=cli_date)
    parser.add_argument("--force", action="store_true", help="classify jobs again that already have a role")
    options = parser.parse_args()
    main(options.date, options.force)
