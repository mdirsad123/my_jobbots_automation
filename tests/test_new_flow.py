"""New flow without network: grouping rules, CV checks, reuse decision, e-mail file format, API behaviour."""
import smtplib
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from ai.errors import AllProvidersUnavailableError, OutputValidationError
from ai.schemas import ROLES
from linkedin.helper import ai_cv_generator as generator
from linkedin.helper import ai_cv_match as matcher
from linkedin.helper import ai_group_jobs as grouping
from linkedin.helper import common, cv_package
from linkedin.services import manual_email_sender as sender

PROFILE = common.BASE_PROFILE.read_text(encoding="utf-8-sig")
EMAIL = "Subject: Application for Data Engineer\n\nDear Hiring Team,\n\n" + "I build Python pipelines. " * 15
INTERVIEW = "# Guide\n\n" + "Explain how a Glue job bookmark works. " * 100


def answer(**changes):
    return {"cv_markdown": PROFILE, "email_reply_text": EMAIL, "interview_prep_markdown": INTERVIEW, **changes}


def problems(**changes):
    with pytest.raises(OutputValidationError) as error:
        generator.check_output(answer(**changes), PROFILE)
    return " ".join(error.value.details["problems"])


# ---------------------------------------------------------------- CV generation

def test_profile_itself_passes():
    assert generator.check_output(answer(), PROFILE)["cv_markdown"].startswith("# **MD IRSAD**")


def test_changed_contact_and_education_are_restored():
    cv = PROFILE.replace("+91-8409718735", "+91-1111111111").replace("9.13 CGPA", "9.9 CGPA")
    fixed = generator.check_output(answer(cv_markdown=cv), PROFILE)["cv_markdown"]
    assert "+91-8409718735" in fixed and "9.13 CGPA" in fixed and "9.9" not in fixed


def test_unsupported_skill_is_dropped():
    cv = PROFILE.replace("PySpark | Pandas | NumPy", "PySpark | Snowflake | Pandas | NumPy", 1)
    fixed = generator.check_output(answer(cv_markdown=cv), PROFILE)["cv_markdown"]
    assert "Snowflake" not in fixed and "PySpark | Pandas" in fixed


@pytest.mark.parametrize("old, new, expected", [
    ("by 80%", "by 95%", "95"),
    ("*Sep 2023 – Jan 2025*", "*Sep 2020 – Jan 2025*", "dates"),
    ("### **JAZZTRACK MANAGEMENT SYSTEM", "### **TRADING ENGINE", "not in the candidate profile"),
])
def test_invented_facts_are_rejected(old, new, expected):
    assert old in PROFILE
    assert expected in problems(cv_markdown=PROFILE.replace(old, new))


def test_email_and_interview_checks():
    assert "Subject" in problems(email_reply_text="Hello " * 100)
    assert "not the candidate" in problems(email_reply_text=EMAIL + " hr@example.com")
    assert "name" in problems(interview_prep_markdown=INTERVIEW + "Md Irsad")


def test_skill_is_not_attached_to_a_project_that_does_not_name_it():
    real = "- Built Lambda/SQS/S3 workflows for invoices, bills, statements, and credit memos."
    stack = "REST APIs | PDF/CSV Automation"
    assert real in PROFILE and stack in PROFILE
    cv = PROFILE.replace(real, real + "\n- Built RAG pipelines with LLM APIs for invoices.").replace(
        stack, stack + " | LLM APIs")
    email = EMAIL + "\n\nI build LLM-powered agents and RAG pipelines.\n\n- Deployed LLM APIs for finance documents.\n"
    data = generator.check_output(answer(cv_markdown=cv, email_reply_text=email), PROFILE)
    assert "RAG pipelines" not in data["cv_markdown"] and stack + " | LLM" not in data["cv_markdown"]
    assert real in data["cv_markdown"] and "LLM APIs | Prompt Automation" in data["cv_markdown"]  # still a skill
    assert "agents" not in data["email_reply_text"] and "Deployed LLM" not in data["email_reply_text"]
    assert "3+ years" in data["email_reply_text"] and "- " in data["email_reply_text"]


def test_special_hyphens_and_placeholder_are_cleaned():
    data = generator.check_output(answer(email_reply_text=EMAIL + "credit‑memo",
                                         interview_prep_markdown=INTERVIEW + "[Candidate] works"), PROFILE)
    assert "credit-memo" in data["email_reply_text"]
    assert data["interview_prep_markdown"].endswith("the candidate works")


@pytest.mark.parametrize("template", ["single-column", "two-column"])
def test_both_templates_give_two_pages_at_most(template, tmp_path):
    import pymupdf
    from build_cvs import build_cv

    markdown = tmp_path / "md_irsad_cv_dataengineer.md"
    markdown.write_text(PROFILE, encoding="utf-8")
    pdf, docx = build_cv(markdown, template)
    with pymupdf.open(pdf) as document:
        assert document.page_count <= 2
        assert "8409718735" in "".join(page.get_text() for page in document)
    assert docx.stat().st_size > 5000


# ---------------------------------------------------------------- reuse

def test_only_gaps_that_a_new_cv_could_close_count():
    cv = PROFILE.replace("Testcontainers | ", "")
    real, honest = matcher.real_gaps(["Python programming", "Testcontainers", "Snowflake"], cv, PROFILE)
    assert real == ["Testcontainers"] and honest == ["Snowflake"]


def match(monkeypatch, tmp_path, ai, email=EMAIL):
    saved, rows = [], []
    monkeypatch.setattr(common, "COMPANY_ROOT", tmp_path)
    old = tmp_path / "2026-12-01" / "dataengineer"
    old.mkdir(parents=True)
    (old / "md_irsad_cv_dataengineer.md").write_text(PROFILE, encoding="utf-8")
    (old / "jd_email_reply_2026-12-01.txt").write_text(email, encoding="utf-8")
    monkeypatch.setattr(matcher, "run_ai", ai)
    monkeypatch.setattr(matcher, "saved_scores", lambda *_args: None)
    monkeypatch.setattr(matcher, "save_package", lambda *args, **kwargs: saved.append(kwargs))
    monkeypatch.setattr(matcher, "replace_row", lambda *args, **kwargs: rows.append(kwargs))
    result = matcher.match_folder(tmp_path / "2026-12-02" / "dataengineer", "dataengineer", "2026-12-02", "JD text")
    return result, saved, rows


def scores(jd, ats):
    data = {"matches": [{"role": "dataengineer", "best_candidate_cv_id": "2026-12-01/dataengineer",
                         "jd_match_score": jd, "ats_compatibility_score": ats,
                         "critical_requirements_missing": ["Snowflake"], "explanation": "x"}]}
    return lambda *_args, validator, **_kwargs: {"data": validator(data), "provider": "fake"}


def test_good_score_reuses_the_package(monkeypatch, tmp_path):
    result, saved, rows = match(monkeypatch, tmp_path, scores(85, 90))
    assert result["status"] == "MATCHED" and saved[0]["origin"] == "REUSED" and rows[0]["reused"] is True


def test_low_score_goes_to_generation(monkeypatch, tmp_path):
    result, saved, _ = match(monkeypatch, tmp_path, scores(79, 90))
    assert result["status"] == "NOT_MATCHED" and not saved


def test_all_roles_are_scored_with_one_question(monkeypatch, tmp_path):
    asked = []
    monkeypatch.setattr(common, "COMPANY_ROOT", tmp_path)
    for role in ("dataengineer", "aiengineer"):
        old = tmp_path / "2026-12-01" / role
        old.mkdir(parents=True)
        (old / f"md_irsad_cv_{role}.md").write_text(PROFILE, encoding="utf-8")
        (old / "jd_email_reply_2026-12-01.txt").write_text(EMAIL, encoding="utf-8")

    def ai(request, *_args, validator, **_kwargs):
        asked.append(request)
        good = [{"role": role, "best_candidate_cv_id": f"2026-12-01/{role}", "jd_match_score": score,
                 "ats_compatibility_score": score, "critical_requirements_missing": [], "explanation": "x"}
                for role, score in (("dataengineer", 90), ("aiengineer", 50))]
        for wrong in (good[:1], [good[0], good[0]], [good[0], {**good[1], "best_candidate_cv_id": good[0]["best_candidate_cv_id"]}]):
            with pytest.raises(OutputValidationError):
                validator({"matches": wrong})
        return {"data": validator({"matches": good})}

    monkeypatch.setattr(matcher, "run_ai", ai)
    monkeypatch.setattr(matcher, "save_package", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(matcher, "replace_row", lambda *_args, **_kwargs: None)
    already = {}
    monkeypatch.setattr(matcher, "saved_scores", lambda folder, *_args: already.get(folder.name))
    day = tmp_path / "2026-12-02"
    folders = [(day / role, role, "JD text") for role in ("dataengineer", "aiengineer")]
    results = matcher.match_folders(folders, "2026-12-02")
    assert [item["status"] for item in results] == ["MATCHED", "NOT_MATCHED"] and len(asked) == 1
    already.update({item["folder"]: {key: item[key] for key in (
        "cv_id", "jd_match_score", "ats_score", "critical_missing", "explanation")} for item in results})
    assert [item["status"] for item in matcher.match_folders(folders, "2026-12-02")] == ["MATCHED", "NOT_MATCHED"]
    assert len(asked) == 1


def test_unreachable_providers_do_not_stop_the_other_roles(monkeypatch, tmp_path):
    def down(*_args, **_kwargs):
        raise AllProvidersUnavailableError("cv_match", [])
    assert match(monkeypatch, tmp_path, down)[0]["status"] == "NOT_MATCHED"


def test_email_for_one_employer_is_never_reused(monkeypatch, tmp_path):
    personal = "To: hr@acme.io\nSubject: Application for Data Engineer – Acme\n\nDear Acme team, " + "text " * 80
    _, saved, _ = match(monkeypatch, tmp_path, scores(85, 90), personal)
    assert "acme" not in saved[0]["email"].casefold()
    assert saved[0]["email"].startswith("Subject: Application for Data Engineer\n")


def test_general_email():
    jd = "## Job 1: Data Engineer | Acme Systems\nETL"
    assert generator.general_email(EMAIL, "dataengineer", PROFILE, PROFILE, jd) == EMAIL
    named = generator.general_email(EMAIL + "I like Acme Systems.", "dataengineer", PROFILE, PROFILE, jd)
    assert "Acme" not in named and generator.check_output(answer(email_reply_text=named), PROFILE)


# ---------------------------------------------------------------- grouping

def test_every_job_needs_exactly_one_assignment():
    item = {"job_id": "J001", "category": "dataengineer", "reason": "ETL", "location": ""}
    assert grouping.check_assignments({"assignments": [item]}, {"J001"})
    for wrong in ([], [item, item], [{**item, "job_id": "J999"}]):
        with pytest.raises(OutputValidationError):
            grouping.check_assignments({"assignments": wrong}, {"J001"})


def job(**changes):
    values = {"title": "Data Engineer", "company": "Acme", "job_hashkey": "h1", "location": "Pune", "url": "",
              "job_poster_by": "R", "posted_by_url": "https://www.linkedin.com/in/r?x=1",
              "emails": ["hr@example.com"], "job_description": "ETL role.\n# Emails: copied@example.com\nPySpark"}
    return SimpleNamespace(**{**values, **changes})


# ---------------------------------------------------------------- e-mail sender reads the new files

@pytest.fixture
def role_folder(tmp_path):
    folder = tmp_path / "2026-12-02" / "dataengineer"
    folder.mkdir(parents=True)
    (folder / "dataengineer_jd.txt").write_text(
        grouping.role_file_text("dataengineer", [job(), job(emails=["HR@example.com", "b@example.com"])],
                                "ALL_MARKETS"), encoding="utf-8")
    cv_package.email_path(folder, "2026-12-02").write_text(EMAIL, encoding="utf-8")
    (folder / "md_irsad_cv_dataengineer.pdf").write_bytes(b"%PDF-1.4 test")
    return folder


def test_sender_finds_cv_text_and_only_header_recipients(role_folder):
    config = sender.discover_role_config(role_name="dataengineer", role_folder=role_folder)
    assert [address.casefold() for address in config.recipients] == ["hr@example.com", "b@example.com"]
    assert config.attachment_path.name == "md_irsad_cv_dataengineer.pdf"


def test_preview_mode_never_opens_smtp(monkeypatch, role_folder):
    def no_smtp(*_args, **_kwargs):
        raise AssertionError("SMTP must not be used")
    monkeypatch.setattr(smtplib, "SMTP", no_smtp)
    monkeypatch.setattr(sender, "open_smtp_connection", no_smtp)
    monkeypatch.setattr(sender, "email_send_enabled", lambda: False)
    monkeypatch.setattr(sender, "load_email_send_history", lambda *_args: {"sent": []})
    monkeypatch.setattr(sender, "find_recent_different_role_send", lambda *_args: None)
    assert sender.process_role_folder("dataengineer", role_folder) == (0, 0)


# ---------------------------------------------------------------- API

@pytest.fixture
def api(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from linkedin import linkedin_fastapi as module
    monkeypatch.setattr(module, "JOB_STATE_DIR", tmp_path / "jobs")
    monkeypatch.setattr(module, "COMPANY_ROOT", tmp_path / "company")
    monkeypatch.setattr(module, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(module, "SCRAP_ROOT", tmp_path / "scarp")
    monkeypatch.delenv("JOBBOTS_API_KEY", raising=False)
    started = []

    class Finished:
        """Stands in for the worker process: completes every job at once."""
        pid = 0
        result = {"failed_roles": []}

        def __init__(self, argv, **_kwargs):
            record = module._load_job(argv[-1])
            started.append(record)
            module._atomic_save({**record, "status": "completed", "result": self.result})

    monkeypatch.setattr(module.subprocess, "Popen", Finished)
    return SimpleNamespace(client=TestClient(module.app, client=("127.0.0.1", 1)), started=started, worker=Finished,
                           company=tmp_path / "company")


def test_new_steps_can_run_again_and_keep_the_run_date(api):
    (api.company / "2026-12-02").mkdir(parents=True)
    for _ in range(2):
        reply = api.client.post("/api/v1/ai-cv-match?run_date=2026-12-02")
        assert reply.status_code == 200 and reply.json()["date"] == "2026-12-02"
    assert len(api.started) == 2


def test_failed_role_is_reported_as_partial(api):
    (api.company / "2026-12-02").mkdir(parents=True)
    api.worker.result = {"failed_roles": ["aiengineer"]}
    reply = api.client.post("/api/v1/ai-cv-generator?run_date=2026-12-02&role=aiengineer").json()
    assert reply["status"] == "partial" and reply["success"] is False
    assert api.started[0]["params"] == {"roles": "aiengineer"}


def test_input_errors(api):
    assert api.client.post("/api/v1/ai-cv-match?run_date=2026-12-02").status_code == 409  # no folder
    assert api.client.post("/api/v1/import-jobs?run_date=2026-02-30").status_code == 422
    body = {"role": "dataengineer", "jd_text": "x" * 300}
    assert api.client.post("/api/v1/on-demand", json={**body, "tag": "../up"}).status_code == 422
    assert api.client.post("/api/v1/on-demand", json={**body, "role": "tester"}).status_code == 422
    assert api.client.post("/api/v1/on-demand", json=body).status_code == 200
    assert not {"on-demand"} & set(ROLES)


# ---------------------------------------------------------------- duplicates on a resumed run

def test_original_of_a_duplicate_stays(monkeypatch):
    original = job(id=1, status="scraped", group_reason=None, first_seen_date=None)
    copy = job(id=2, status="excluded", group_reason="duplicate of h1", first_seen_date=None, job_hashkey="h2")

    @contextmanager
    def session():
        yield SimpleNamespace(scalars=lambda _query: SimpleNamespace(all=lambda: [original, copy]),
                              execute=lambda *_args: None)

    monkeypatch.setattr(grouping, "get_db_session", session)
    grouping.mark_duplicates("2026-12-02")
    assert original.status == "scraped"


# ---------------------------------------------------------------- saved answers

def test_same_question_is_asked_once(monkeypatch):
    asked = []

    def ask(request, validator):
        asked.append(request)
        return {"run_id": "r", "provider": "claude_web", "model": None, "attempts": [], "data": validator({"x": 1})}

    @contextmanager
    def session():
        yield SimpleNamespace(add=lambda _row: None)

    monkeypatch.setattr(common, "execute_ai_task", ask)
    monkeypatch.setattr(common, "get_db_session", session)

    def run(day, text, validator=lambda data: data, **options):
        request = common.AIRequest("cv_match", "system", f"DATE={day}\n{text}")
        return common.run_ai(request, day, validator=validator, **options)["data"]

    assert run("2026-12-01", "JD") == run("2026-12-02", "JD") == {"x": 1}
    assert len(asked) == 1  # another day, same JD
    run("2026-12-02", "other JD")
    run("2026-12-02", "JD", force=True)
    assert len(asked) == 3
    rejected = iter([OutputValidationError("profile changed")])

    def check(data):
        for error in rejected:
            raise error
        return data
    run("2026-12-02", "JD", validator=check)
    assert len(asked) == 4


# ---------------------------------------------------------------- no repeated or unfinished e-mails

def test_rerun_sends_only_what_is_missing(monkeypatch, tmp_path):
    sent = []

    @contextmanager
    def smtp():
        yield SimpleNamespace(send_message=lambda _msg, from_addr, to_addrs: sent.extend(to_addrs))

    monkeypatch.setattr(sender, "open_smtp_connection", smtp)
    monkeypatch.setattr(sender, "email_send_enabled", lambda: True)
    monkeypatch.setattr(sender, "build_message", lambda **_kwargs: None)
    monkeypatch.setattr(sender.time, "sleep", lambda _seconds: None)
    for people in (["a@x.io"], ["A@x.io", "b@x.io"], ["a@x.io", "b@x.io"]):
        sender.send_all_emails(people, "s", "b", [], role_name="aiengineer", history_path=tmp_path / "h.json")
    sender.send_all_emails(["a@x.io"], "s", "b", [], role_name="dataengineer", history_path=tmp_path / "h.json")
    assert sent == ["a@x.io", "b@x.io"]


def test_notes_for_the_sender_never_reach_a_recruiter(tmp_path):
    path = tmp_path / "mail.txt"
    for note in ("Note for sender: Do not send the same email to every address.",
                 "Note: This is a generic role-level template. Customize the role."):
        path.write_text(f"{EMAIL}\n\n{note}\n", encoding="utf-8")
        body = sender.load_email_reply(path)[1]
        assert "Note" not in body and "Python pipelines" in body
    path.write_text(f"{EMAIL}\n\nNote: I can join immediately.", encoding="utf-8")
    assert "join immediately" in sender.load_email_reply(path)[1]
