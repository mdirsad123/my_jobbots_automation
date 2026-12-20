"""Score today's JDs against earlier CVs and reuse a package that is good enough.

    python -m linkedin.helper.ai_cv_match [--date YYYY-MM-DD] [--force]

All roles go into ONE question and come back in one JSON answer. The AI gives the scores. Python decides: JD >= 80, ATS >= 80 (CV_MATCH_MIN_SCORE) and no critical gap.
MATCHED     -> the earlier CV, e-mail and interview preparation are copied; PDF and DOCX are rebuilt
               in the template from .env, so an old layout never comes back.
NOT_MATCHED -> the role is returned for CV generation.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import select

from ai.errors import AllProvidersUnavailableError, OutputValidationError
from ai.provider_result import AIRequest
from ai.schemas import CV_MATCH_SCHEMA, ROLES
from ai.settings import OP_CV_MATCH
from ai.validators import decide_cv_match
from linkedin.db import get_db_session, init_db
from linkedin.helper import common
from linkedin.helper.common import (
    BASE_PROFILE, PROMPT_DIR, ROLE_LABELS, cv_markdown_path, day_folder, jd_for_prompt, jd_path, read_jd,
    profile_for, replace_row, role_project, roles_with_jd, run_ai, sha256, unsupported_by_profile, write_text,
)
from linkedin.helper.cv_facts import is_general_email, standard_email, without_sender_notes
from linkedin.helper.cv_package import is_current, save_package
from linkedin.models import CVMatch
from utils.run_date import cli_date, resolve_run_date

_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class ExistingCV:
    cv_id: str  # <date>/<role>
    folder: Path
    text: str

    def newest(self, pattern: str) -> Path | None:
        return max(self.folder.glob(pattern), default=None)

    @property
    def email(self) -> Path | None:
        return self.newest("*email_reply*.txt")

    @property
    def interview(self) -> Path | None:
        return self.newest("interview_prep_*.md")


def catalogue(role: str, run_date: str) -> list[ExistingCV]:
    """The newest different CVs of this role from earlier days that also have an e-mail text."""
    limit = max(1, int(os.getenv("CV_MATCH_MAX_CANDIDATES_PER_ROLE", "4")))
    found: list[ExistingCV] = []
    seen: set[str] = set()
    days = [path for path in common.COMPANY_ROOT.glob("*")
            if path.is_dir() and _DAY.fullmatch(path.name) and path.name < run_date]
    for day in sorted(days, reverse=True):
        folder = day / role
        path = cv_markdown_path(folder, role)
        if not path.is_file():
            continue
        cv = ExistingCV(f"{day.name}/{role}", folder, path.read_text(encoding="utf-8-sig").strip())
        if cv.email and sha256(cv.text) not in seen:
            seen.add(sha256(cv.text))
            found.append(cv)
        if len(found) >= limit:
            break
    return found


@dataclass(frozen=True)
class Candidate:
    """One role folder that needs a decision."""

    folder: Path
    role: str
    jd: str
    cvs: dict[str, ExistingCV]


def build_request(candidates: list[Candidate], run_date: str) -> AIRequest:
    """One question for all roles."""
    limit = min(120_000, 300_000 // len(candidates))
    parts = ["CANDIDATE PROFILE", BASE_PROFILE.read_text(encoding="utf-8"), ""]
    for item in candidates:
        parts += [f"===== ROLE: {item.role} ({ROLE_LABELS[item.role]}) =====", ""]
        if project := role_project(item.role):
            parts += ["EXTRA PROFILE PROJECT, FOR THIS ROLE ONLY", project, ""]
        parts += ["EXISTING CV CATALOGUE"]
        for cv in item.cvs.values():
            parts += [f"CV_ID: {cv.cv_id}", "BEGIN_CV", cv.text, "END_CV", ""]
        parts += ["TODAY'S JOB DESCRIPTIONS", "BEGIN_JD", jd_for_prompt(item.jd, limit), "END_JD", ""]
    return AIRequest(
        operation=OP_CV_MATCH, schema_name="cv_match", output_schema=CV_MATCH_SCHEMA,
        system_prompt=(PROMPT_DIR / "cv_match.md").read_text(encoding="utf-8"), user_prompt="\n".join(parts),
        max_output_tokens=16000, effort="high",
        log_context={"run_date": run_date, "role": ",".join(item.role for item in candidates),
                     "candidates": sum(len(item.cvs) for item in candidates)})


def check_matches(data: dict, candidates: list[Candidate]) -> dict:
    """Every role once, each with a CV of its own catalogue."""
    expected = {item.role: item for item in candidates}
    problems = [] if sorted(match["role"] for match in data["matches"]) == sorted(expected) else [
        f"matches must have exactly one entry for each of: {', '.join(expected)}"]
    for match in data["matches"]:
        known = expected[match["role"]].cvs if match["role"] in expected else {}
        if match["best_candidate_cv_id"] not in known:
            problems.append(f"{match['role']}: best_candidate_cv_id must be one of: {', '.join(known)}")
    if problems:
        raise OutputValidationError("cv_match: wrong roles or CV_IDs", details={"problems": problems})
    return data


def real_gaps(missing: list[str], cv: str, profile: str) -> tuple[list[str], list[str]]:
    """Check the AI's list of gaps word by word.

    First list: in the profile but not in this CV, so a new CV would really be better.
    Second list: not in the profile either, so a new CV could not truthfully add it.
    """
    honest = unsupported_by_profile(missing, profile)
    not_in_cv = unsupported_by_profile(missing, cv)
    return [item for item in not_in_cv if item not in honest], honest


def saved_scores(folder: Path, run_date: str, jd_sha256: str) -> dict | None:
    """Scores that this folder already got today for exactly this JD."""
    with get_db_session() as session:
        row = session.scalar(select(CVMatch).where(
            CVMatch.run_date == date.fromisoformat(run_date), CVMatch.folder == folder.name,
            CVMatch.jd_sha256 == jd_sha256, CVMatch.jd_match_score.is_not(None)))
        return row and {"cv_id": row.cv_id, "jd_match_score": row.jd_match_score, "ats_score": row.ats_score,
                        "critical_missing": row.critical_missing, "explanation": row.explanation}


def ask_scores(candidates: list[Candidate], run_date: str, force: bool) -> dict[str, dict]:
    """{role: scores} from one AI answer."""
    name = ",".join(item.folder.name for item in candidates)[:80]
    data = run_ai(build_request(candidates, run_date), run_date, role=name, force=force,
                  validator=lambda answer: check_matches(answer, candidates))["data"]
    by_role = {item.role: item for item in candidates}
    scores = {}
    for match in data["matches"]:
        cv = by_role[match["role"]].cvs[match["best_candidate_cv_id"]]
        missing, gaps = real_gaps(match["critical_requirements_missing"], cv.text,
                                  profile_for(match["role"]))
        scores[match["role"]] = {
            "cv_id": cv.cv_id, "jd_match_score": match["jd_match_score"],
            "ats_score": match["ats_compatibility_score"], "critical_missing": missing,
            "explanation": match["explanation"] + (f" Not in the profile either: {', '.join(gaps)}." if gaps else "")}
    return scores


def reuse_package(item: Candidate, cv: ExistingCV, run_date: str) -> None:
    email = without_sender_notes(cv.email.read_text(encoding="utf-8-sig"))
    profile = profile_for(item.role)
    old_jd = jd_path(cv.folder, item.role)
    if not is_general_email(email, profile, item.jd + "\n" + (read_jd(old_jd) if old_jd.is_file() else "")):
        print(f"[match] {item.folder.name}: the earlier e-mail was for one employer; standard e-mail used", flush=True)
        email = standard_email(item.role, cv.text, profile)
    save_package(item.folder, item.role, run_date, cv=cv.text, email=email,
                 interview=cv.interview.read_text(encoding="utf-8-sig") if cv.interview else None,
                 jd_sha256=sha256(item.jd), origin="REUSED", source_cv_id=cv.cv_id)


def match_folders(folders: list[tuple[Path, str, str]], run_date: str, force: bool = False) -> list[dict]:
    """Score all (folder, role, jd) with ONE question, then save each decision and reuse the CVs that qualify."""
    candidates = [Candidate(folder, role, jd, {cv.cv_id: cv for cv in catalogue(role, run_date)})
                  for folder, role, jd in folders]
    scores: dict[str, dict] = {}
    for item in candidates:
        saved = None if force else saved_scores(item.folder, run_date, sha256(item.jd))
        if saved and saved["cv_id"] in item.cvs:
            print(f"[match] {item.folder.name}: already scored today, no AI call", flush=True)
            scores[item.role] = saved
    failure = "no earlier CV of this role"
    if waiting := [item for item in candidates if item.cvs and item.role not in scores]:
        try:
            scores |= ask_scores(waiting, run_date, force)
        except AllProvidersUnavailableError as exc:  # no score = no reuse; generation goes on
            print(f"[match] {exc}", flush=True)
            failure = "no AI provider could score it"

    results = []
    for item in candidates:
        result = scores.get(item.role)
        if result:
            status, reasons = decide_cv_match(
                jd_match_score=result["jd_match_score"], ats_compatibility_score=result["ats_score"],
                candidate_cv_known=True, critical_requirements_missing=result["critical_missing"])
        else:
            status, reasons = "NOT_MATCHED", [failure if item.cvs else "no earlier CV of this role"]
            result = {"cv_id": None, "jd_match_score": None, "ats_score": None, "critical_missing": [],
                      "explanation": None}
        result = {"status": status, "reasons": reasons, **result}
        if status == "MATCHED":
            reuse_package(item, item.cvs[result["cv_id"]], run_date)
        replace_row(CVMatch, run_date, item.folder.name, role=item.role, jd_sha256=sha256(item.jd),
                    reused=status == "MATCHED", **result)
        print(f"[match] {item.folder.name}: {status} jd={result['jd_match_score']} ats={result['ats_score']} "
              f"cv={result['cv_id']} {'; '.join(reasons)}", flush=True)
        results.append({"folder": item.folder.name, "role": item.role, **result})
    return results


def match_folder(folder: Path, role: str, run_date: str, jd: str, force: bool = False) -> dict:
    return match_folders([(folder, role, jd)], run_date, force)[0]


def write_summary(run_date: str) -> Path:
    """company/<date>/cv_match_result.json: every scored role of the day, matched or not."""
    with get_db_session() as session:
        rows = {row.folder: row for row in session.scalars(
            select(CVMatch).where(CVMatch.run_date == date.fromisoformat(run_date), CVMatch.folder.in_(ROLES)))}
    path = day_folder(run_date) / "cv_match_result.json"
    write_text(path, json.dumps({
        "run_date": run_date,
        "matched_roles": [role for role, row in rows.items() if row.status == "MATCHED"],
        "unmatched_roles": [role for role, row in rows.items() if row.status != "MATCHED"],
        "roles": {role: {key: getattr(row, key) for key in (
            "status", "cv_id", "jd_match_score", "ats_score", "critical_missing", "reasons", "explanation")}
                  for role, row in rows.items()}}, indent=2, ensure_ascii=False))
    return path


def main(run_date: str | None = None, force: bool = False) -> dict:
    """{"matched_roles", "unmatched_roles", "already_done", "results"}"""
    run_date = resolve_run_date(run_date)
    init_db()
    waiting, done = [], []
    for role in roles_with_jd(run_date):
        folder = day_folder(run_date) / role
        jd = read_jd(jd_path(folder, role))
        if not force and is_current(folder, role, run_date, sha256(jd)):
            print(f"[match] {role}: a package for this JD already exists", flush=True)
            done.append(role)
        else:
            waiting.append((folder, role, jd))
    results = match_folders(waiting, run_date, force) if waiting else []
    print(f"[match] all roles: {write_summary(run_date)}", flush=True)
    return {"run_date": run_date, "already_done": done, "results": results,
            "matched_roles": [item["role"] for item in results if item["status"] == "MATCHED"],
            "unmatched_roles": [item["role"] for item in results if item["status"] != "MATCHED"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", type=cli_date)
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()
    main(options.date, options.force)
