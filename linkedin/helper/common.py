"""Shared by grouping, matching, reuse and CV generation."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from datetime import date
from pathlib import Path
from typing import Any, Callable

from sqlalchemy import delete

from ai.errors import AllProvidersUnavailableError, InputValidationError, OutputValidationError
from ai.observability import ai_runs_root
from ai.provider_result import AIRequest
from ai.provider_router import execute_ai_task
from ai.schemas import ROLES
from linkedin.db import PROJECT_ROOT, get_db_session
from linkedin.models import AIRun

SPECIFIC_DIR = PROJECT_ROOT / "job_profile" / "specific"
COMPANY_ROOT = SPECIFIC_DIR / "company"
BASE_PROFILE = SPECIFIC_DIR / "md_irsad.md"
# Added to the profile only for these roles, as the first project.
ROLE_PROJECTS = {"fintech_algotrading": SPECIFIC_DIR / "md_irsad_algotrading_project.md"}
PROMPT_DIR = PROJECT_ROOT / "linkedin" / "prompt"

ROLE_LABELS = {
    "pythondeveloper": "Python Developer",
    "dataengineer": "Data Engineer",  # AWS / Azure / GCP
    "aiengineer": "AI Engineer",
    "fintech_algotrading": "FinTech & AlgoTrading",
}

_JOB_SPLIT = re.compile(r"(?m)^(?=## Job \d+:)")


def role_project(role: str | None) -> str:
    """The project only this role may use (AlgoAgentX for fintech_algotrading), or ''."""
    extra = ROLE_PROJECTS.get(role or "")
    if not extra or not extra.is_file():
        return ""
    return re.sub(r"<!--.*?-->", "", extra.read_text(encoding="utf-8-sig"), flags=re.DOTALL).strip()


def profile_for(role: str | None = None) -> str:
    """md_irsad.md, plus the role's own project at the top of PROJECTS."""
    profile = BASE_PROFILE.read_text(encoding="utf-8-sig")
    if not (project := role_project(role)):
        return profile
    heading = re.search(r"(?m)^## \**PROJECTS\**[^\n]*\n", profile)
    if not heading:
        raise InputValidationError(f"{BASE_PROFILE.name} has no PROJECTS section for the {role} project")
    return profile[:heading.end()] + "\n" + project + "\n\n" + profile[heading.end():].lstrip("\n")


def day_folder(run_date: str) -> Path:
    return COMPANY_ROOT / run_date


def jd_path(folder: Path, role: str) -> Path:
    return folder / f"{role}_jd.txt"


def cv_markdown_path(folder: Path, role: str) -> Path:
    return folder / f"md_irsad_cv_{role}.md"


def roles_with_jd(run_date: str) -> list[str]:
    return [role for role in ROLES if jd_path(day_folder(run_date) / role, role).is_file()]


def read_jd(path: Path) -> str:
    text = path.read_text(encoding="utf-8-sig", errors="replace").strip()
    if len(" ".join(text.split())) < 200:
        raise InputValidationError(f"The JD file has almost no text: {path}")
    return text


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_text(path: Path, text: str) -> None:
    """Write completely or not at all."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as file:
            file.write(text.rstrip() + "\n")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def jd_for_prompt(text: str, limit: int = 120_000) -> str:
    """The JD without contact lines. A very long role file keeps the start of EVERY job, not only the first jobs."""
    text = re.sub(r"(?im)^# (Emails|postedbyurl):.*\n?", "", text)
    if len(text) <= limit:
        return text
    head, *jobs = _JOB_SPLIT.split(text)
    if not jobs:
        return text[:limit]
    share = max(300, (limit - len(head)) // len(jobs))
    return head + "".join(job if len(job) <= share else job[:share].rstrip() + " ...\n\n" for job in jobs)


def unsupported_by_profile(items: list[str], profile: str) -> list[str]:
    """The items (skills, requirements) with at least one word that the candidate profile does not contain."""
    known = set(re.findall(r"[a-z0-9+#]+", profile.casefold()))
    known |= {word.rstrip("s") for word in known}
    return [item for item in items if not all(word in known or word.rstrip("s") in known
                                              for word in re.findall(r"[a-z0-9+#]+", item.casefold()))]


def prompt_sections(path: Path, start: str, end: str) -> str:
    """The part of the user's own prompt file from heading ``start`` up to heading ``end``."""
    text = path.read_text(encoding="utf-8")
    first, last = text.find(start), text.find(end)
    if first < 0 or last <= first:
        raise InputValidationError(f"{path.name} no longer contains the headings {start!r} ... {end!r}")
    return text[first:last].strip()


def answer_path(request: AIRequest) -> Path:
    """One file per question. The run date is left out, so the same JD on another day is the same question."""
    question = json.dumps([request.operation, request.system_prompt,
                           re.sub(r"\ADATE=.*\n", "", request.user_prompt), request.output_schema], sort_keys=True)
    return ai_runs_root() / "answers" / f"{request.operation}_{sha256(question)}.json"


def saved_answer(path: Path, validator: Callable[[Any], Any]) -> dict | None:
    """An earlier accepted answer that still passes today's checks."""
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        return {**saved, "data": validator(saved["data"])}
    except (OSError, ValueError, KeyError, OutputValidationError):
        return None


def run_ai(request: AIRequest, run_date: str, *, validator: Callable[[Any], Any], role: str | None = None,
           force: bool = False) -> dict:
    """execute_ai_task plus one row in ai_runs, also when every provider failed.

    A question that was answered before is not asked again, unless ``force`` is set.
    """
    path = answer_path(request)
    if not force and (saved := saved_answer(path, validator)):
        print(f"[ai] {request.operation} {role or ''} saved answer of {saved['provider']} used, no AI call", flush=True)
        return saved
    row = {"run_date": date.fromisoformat(run_date), "operation": request.operation, "role": role}
    try:
        outcome = execute_ai_task(request, validator=validator)
    except AllProvidersUnavailableError as exc:
        run_id = exc.attempts[0]["run_id"] if exc.attempts else "none"
        with get_db_session() as session:
            session.add(AIRun(run_id=run_id, status="FAILED", attempts=exc.attempts, **row))
        raise
    with get_db_session() as session:
        session.add(AIRun(run_id=outcome["run_id"], status="COMPLETED", provider=outcome["provider"],
                          model=outcome["model"], attempts=outcome["attempts"], **row))
    print(f"[ai] {request.operation} {role or ''} answered by {outcome['provider']} ({outcome['model'] or 'web'})",
          flush=True)
    write_text(path, json.dumps({key: outcome[key] for key in ("run_id", "provider", "model", "data")},
                                ensure_ascii=False))
    return outcome


def replace_row(model: type, run_date: str, folder: str, **values: Any) -> None:
    """Keep one current row per day and folder (cv_matches, cv_packages)."""
    day = date.fromisoformat(run_date)
    with get_db_session() as session:
        session.execute(delete(model).where(model.run_date == day, model.folder == folder))
        session.add(model(run_date=day, folder=folder, **values))
