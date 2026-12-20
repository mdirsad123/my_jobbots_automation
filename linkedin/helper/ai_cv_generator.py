"""Generate the CV, e-mail text and interview preparation for roles that could not reuse a CV.

    python -m linkedin.helper.ai_cv_generator [--date YYYY-MM-DD] [--force] [role ...]

The AI returns text only. Python keeps name, contact line and education exactly as in md_irsad.md,
removes skills that the profile does not contain, checks the facts and builds PDF and DOCX.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from ai.errors import AllProvidersUnavailableError, InputValidationError, OutputValidationError
from ai.provider_result import AIRequest
from ai.schemas import CV_GENERATE_SCHEMA, ROLES
from ai.settings import OP_CV_GENERATE
from linkedin.db import init_db
from linkedin.helper.common import (
    BASE_PROFILE, PROMPT_DIR, ROLE_LABELS, SPECIFIC_DIR, day_folder, jd_for_prompt, jd_path, prompt_sections,
    profile_for, read_jd, roles_with_jd, run_ai, sha256, unsupported_by_profile,
)
from linkedin.helper.cv_facts import EMAIL_TITLES, clean_cv_work, clean_email, is_general_email, standard_email
from linkedin.helper.cv_package import is_current, save_package
from utils.run_date import cli_date, resolve_run_date

MASTER_PROMPT = SPECIFIC_DIR / "master_prompt.txt"
REQUIRED_SECTIONS = ("PROFESSIONAL SUMMARY", "TECHNICAL SKILLS", "PROFESSIONAL EXPERIENCE", "PROJECTS", "EDUCATION",
                     "TARGET ROLES")
_EMAIL = re.compile(r"[\w.%+\-]+@[\w.\-]+\.[A-Za-z]{2,}")
# 80%, 30GB, 5 years, 10K users ...: every number like this must already be in the profile.
_METRIC = re.compile(r"\b(\d[\d,.]*)\s*\+?\s*(%|percent|GB|TB|PB|MB|K\b|M\b|million|billion|lakh|crore|years?|x\b|"
                     r"users|clients|customers|records|requests)", re.IGNORECASE)
_SECTION = re.compile(r"(?m)^##\s+(?!#)(.+)$")


def _fold(text: str) -> str:
    """Comparable text: no Markdown marks, one kind of dash, single spaces."""
    return " ".join(re.sub(r"[–—−]", "-", text.replace("*", "")).casefold().split())


def plain_characters(text: str) -> str:
    """Normal hyphens and spaces: an ATS does not find 'credit\u2011memo' when it searches for 'credit-memo'."""
    return re.sub("[\u2010\u2011\u00ad]", "-", text).replace("\u00a0", " ").replace("\u202f", " ").strip()


def section_span(markdown: str, title: str) -> tuple[int, int] | None:
    """Start and end of '## TITLE ...' including its heading."""
    headings = list(_SECTION.finditer(markdown))
    for index, match in enumerate(headings):
        if _fold(match[1]).startswith(_fold(title)):
            return match.start(), headings[index + 1].start() if index + 1 < len(headings) else len(markdown)
    return None


def metrics(text: str) -> set[str]:
    return {f"{number.rstrip('.,').replace(',', '')} {unit.casefold().rstrip('s').replace('percent', '%')}"
            for number, unit in _METRIC.findall(text)}


def unsupported_skills(cv: str, profile: str) -> list[str]:
    """Skills listed in TECHNICAL SKILLS whose words are not all in the profile."""
    span = section_span(cv, "TECHNICAL SKILLS")
    lines = cv[slice(*span)].splitlines()[1:] if span else []
    return unsupported_by_profile([item.strip() for line in lines
                                   for item in re.split(r"\s*[|•]\s*", line.split(":**")[-1])], profile)


def keep_fixed_facts(cv: str, profile: str) -> str:
    """Name, contact line and education always come from the profile; unsupported skills are removed."""
    cv = re.sub(r"<!--.*?-->", "", cv, flags=re.DOTALL).replace("\r\n", "\n").strip()
    profile = re.sub(r"<!--.*?-->", "", profile, flags=re.DOTALL).replace("\r\n", "\n")
    first_section = _SECTION.search(cv)
    if first_section is None:
        return cv  # check_cv reports the missing sections
    base_header = [line.strip() for line in profile[:_SECTION.search(profile).start()].splitlines() if line.strip()]
    name = next(line for line in base_header if line.startswith("# "))
    contact = next(line for line in base_header if _EMAIL.search(line))
    base_headline = next(line for line in base_header if line.startswith("**"))
    headline = next((line.strip() for line in cv[:first_section.start()].splitlines()
                     if line.strip().startswith("**") and not _EMAIL.search(line)), base_headline)
    cv = f"{name}\n{headline}\n{contact}\n\n---\n\n{cv[first_section.start():]}"

    if span := section_span(cv, "EDUCATION"):
        base = section_span(profile, "EDUCATION")
        cv = cv[:span[0]] + profile[base[0]:base[1]].rstrip() + "\n\n" + cv[span[1]:]
    dropped = unsupported_skills(cv, profile)
    if dropped:
        print(f"[cv] skills not in {BASE_PROFILE.name}, left out: {', '.join(dropped)}", flush=True)
        start, end = section_span(cv, "TECHNICAL SKILLS")
        lines = []
        for line in cv[start:end].splitlines():
            label, mark, items = line.partition(":**")
            if mark:
                kept = [item.strip() for item in re.split(r"\s*[|•]\s*", items) if item.strip() not in dropped]
                line = f"{label}:** {' | '.join(item for item in kept if item)}" if any(kept) else ""
            lines.append(line)
        cv = cv[:start] + "\n".join(lines).rstrip() + "\n\n" + cv[end:]
    return cv.strip()


def check_cv(cv: str, profile: str) -> list[str]:
    from cv_markdown import parse_cv
    from cv_pdf import CVTooLongError, word_scale

    problems = [f"cv_markdown: section '## **{title}**' is missing" for title in REQUIRED_SECTIONS
                if section_span(cv, title) is None
                and not (title == "PROJECTS" and section_span(cv, "SELECTED PROJECTS"))]
    experience = profile[slice(*section_span(profile, "PROFESSIONAL EXPERIENCE"))]
    cv_lines = [_fold(line).removeprefix("### ") for line in cv.splitlines() if line.strip()]
    for heading, period in re.findall(r"(?m)^### (.+)\n\*([^*\n]+)\*", experience):
        if _fold(heading) not in cv_lines:
            problems.append(f"cv_markdown: job heading must be unchanged: {heading}")
        elif _fold(period) not in cv_lines[cv_lines.index(_fold(heading)) + 1:][:1]:
            problems.append(f"cv_markdown: below '{heading}' the employment dates must be unchanged: {period}")
    if projects := section_span(cv, "PROJECTS") or section_span(cv, "SELECTED PROJECTS"):
        for heading in re.findall(r"(?m)^### (.+)$", cv[slice(*projects)]):
            project = re.split(r" - | \| ", _fold(heading))[0]
            if project not in _fold(profile):
                problems.append(f"cv_markdown: project is not in the candidate profile: {heading}")
    if invented := sorted(metrics(cv) - metrics(profile)):
        problems.append(f"cv_markdown: numbers that are not in the candidate profile: {', '.join(invented)}")
    if problems:
        return problems
    try:
        for template in ("single-column", "two-column"):
            word_scale(parse_cv(cv), template)
    except CVTooLongError:
        problems.append("cv_markdown: longer than two pages; shorten bullets and the summary")
    return problems


def check_output(data: dict, profile: str) -> dict:
    """Fix what Python can fix, report the rest so the AI can correct it."""
    cv = keep_fixed_facts(plain_characters(data["cv_markdown"]), profile)
    cv, unproven_cv = clean_cv_work(cv, profile)
    email, unproven_email = clean_email(plain_characters(data["email_reply_text"]), profile)
    for place, removed in (("CV", unproven_cv), ("e-mail", unproven_email)):
        if removed:
            print(f"[cv] {place}: not proven by the profile, removed: {' // '.join(removed)}", flush=True)
    interview = re.sub(r"(?i)\[candidate('s)? name\]|\[candidate\]", "the candidate",
                       plain_characters(data["interview_prep_markdown"]))
    problems = check_cv(cv, profile)
    own = {address.casefold() for address in _EMAIL.findall(profile)}
    if not re.match(r"Subject:\s*\S", email):
        problems.append("email_reply_text: the first line must be 'Subject: ...'")
    if len(email) < 300:
        problems.append("email_reply_text: too short")
    if {address.casefold() for address in _EMAIL.findall(email)} - own:
        problems.append("email_reply_text: contains an e-mail address that is not the candidate's")
    if invented := sorted(metrics(email) - metrics(profile)):
        problems.append(f"email_reply_text: numbers that are not in the candidate profile: {', '.join(invented)}")
    if len(interview) < 3000:
        problems.append("interview_prep_markdown: too short for an interview guide")
    name = re.search(r"(?m)^# \**([^*\n]+)", profile)[1].strip()
    if name.casefold() in interview.casefold() or any(address in interview.casefold() for address in own):
        problems.append("interview_prep_markdown: must not contain the candidate's name or e-mail address")
    if problems:
        raise OutputValidationError("cv_generate: the answer failed the checks", details={"problems": problems})
    return {"cv_markdown": cv, "email_reply_text": email, "interview_prep_markdown": interview}


def build_request(role: str, jd: str, run_date: str, profile: str) -> AIRequest:
    rules = prompt_sections(MASTER_PROMPT, "1A. ROLE AGGREGATION AND SOURCE PRIORITY",
                            "13. FILE NAMING AND ROLE ZIP OUTPUT CONTRACT")
    return AIRequest(
        operation=OP_CV_GENERATE, schema_name="cv_generate", output_schema=CV_GENERATE_SCHEMA,
        system_prompt=f"{rules}\n\n{(PROMPT_DIR / 'cv_generate.md').read_text(encoding='utf-8').strip()}",
        user_prompt="\n".join([f"DATE={run_date}", f"ROLE={ROLE_LABELS[role]}", "", "CANDIDATE PROFILE",
                               "BEGIN_PROFILE", profile.strip(), "END_PROFILE", "", "JOB DESCRIPTIONS", "BEGIN_JD",
                               jd_for_prompt(jd), "END_JD"]),
        max_output_tokens=32000, effort="high", log_context={"run_date": run_date, "role": role})


def general_email(email: str, role: str, cv: str, profile: str, jd: str) -> str:
    """One e-mail goes to every recruiter of the day: fixed subject, and never the name of one employer."""
    email = re.sub(r"\A\s*Subject:[^\n]*", f"Subject: Application for {EMAIL_TITLES[role]}", email)
    if is_general_email(email, profile, jd):
        return email
    print("[cv] e-mail names one employer; the standard e-mail is used", flush=True)
    return standard_email(role, cv, profile)


def generate_folder(folder: Path, role: str, run_date: str, jd: str, force: bool = False) -> dict:
    profile = profile_for(role)
    outcome = run_ai(build_request(role, jd, run_date, profile), run_date, role=folder.name,
                     validator=lambda data: check_output(data, profile), force=force)
    data = outcome["data"]
    save_package(folder, role, run_date, cv=data["cv_markdown"], email=general_email(data["email_reply_text"], role, data["cv_markdown"], profile, jd),
                 interview=data["interview_prep_markdown"], jd_sha256=sha256(jd), origin="GENERATED",
                 provider=outcome["provider"])
    return {"folder": folder.name, "role": role, "status": "GENERATED", "provider": outcome["provider"]}


def main(run_date: str | None = None, roles: list[str] | None = None, force: bool = False) -> dict:
    """Every role with a JD and without a current package, or only ``roles``. One failed role does not stop the rest."""
    run_date = resolve_run_date(run_date)
    init_db()
    available = roles_with_jd(run_date)
    if unknown := sorted(set(roles or []) - set(ROLES)):
        raise InputValidationError(f"Unknown role(s): {', '.join(unknown)}. Use: {', '.join(ROLES)}")
    if missing := sorted(set(roles or []) - set(available)):
        raise InputValidationError(f"No JD file for {run_date}: {', '.join(missing)}")
    results = []
    for role in [role for role in available if roles is None or role in roles]:
        folder = day_folder(run_date) / role
        jd = read_jd(jd_path(folder, role))
        if not force and is_current(folder, role, run_date, sha256(jd)):
            results.append({"folder": role, "role": role, "status": "ALREADY_DONE"})
            continue
        try:
            results.append(generate_folder(folder, role, run_date, jd, force))
        except AllProvidersUnavailableError as exc:
            print(f"[cv] {role}: FAILED {exc}", flush=True)
            results.append({"folder": role, "role": role, "status": "FAILED", "error": str(exc)})
    return {"run_date": run_date, "results": results,
            "failed_roles": [item["role"] for item in results if item["status"] == "FAILED"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roles", nargs="*")
    parser.add_argument("--date", type=cli_date)
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()
    sys.exit(1 if main(options.date, options.roles or None, options.force)["failed_roles"] else 0)
