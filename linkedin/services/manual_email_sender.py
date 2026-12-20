"""
python -m linkedin.services.manual_email_sender

Automatically send job-application emails for all supported role folders
inside one daily company folder.

Expected folder structure
-------------------------
job_profile/
└── specific/
    └── company/
        └── 2026-09-17/
            ├── pythondeveloper/
            ├── dataengineer/
            ├── aiengineer/
            └── fintech_algotrading/

For every role folder that exists, the script automatically discovers:

1. EMAIL_REPLY_TEXT_PATH
   - Prefer a .txt file whose filename contains "email_reply".
   - Subject may occur after To: or other header lines.

2. JD file
   - Prefer an exact file named "jd.txt".
   - Otherwise find a .txt file containing "jd" in the filename,
     excluding the email-reply file.

3. Recipient emails
   - Read only lines beginning with:
         # Emails:
   - Extract all comma-separated email addresses from those lines.

4. CV attachment
   - Find a .pdf file whose filename contains "cv".
   - If several CV PDFs exist, prefer one containing "md_irshad_cv".
   - The script refuses to guess if more than one ambiguous CV remains.

Usage
-----
From Python:
    main("job_profile/specific/company/2026-09-17")

From command line:
    python -m linkedin.services.manual_email_sender "job_profile/specific/company/2026-09-17"

Environment variables
---------------------
EMAIL_ADDRESS
EMAIL_PASSWORD

EMAIL_PASSWORD should be a Gmail App Password. It is intentionally not
hard-coded in this script.
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import smtplib
import ssl
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable, Sequence

# Prevent Windows cp1252 consoles (including redirected FastAPI worker logs)
# from crashing when printing emoji or Unicode symbols.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(errors="backslashreplace")
        except (OSError, ValueError):
            pass

# ============================================================================
# SENDER SETTINGS
# ============================================================================

# Existing email-send configuration remains environment-driven. Never retain a
# credential fallback in source code; drafts can still be generated/read locally.
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / ".env")
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "").strip()
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "").strip()
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SEND_DELAY_SECONDS = 2

# Every email uses this greeting, regardless of recipient address.
RECIPIENT_NAME = "Recruiter"

# ============================================================================
# DAILY ROLE FOLDERS
# ============================================================================

# Process only these known folders, in this exact order.
# Missing folders are skipped automatically.
ROLE_FOLDERS = (
    "pythondeveloper",
    "dataengineer",
    "aiengineer",
    "fintech_algotrading",
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
# Sent e-mails are recorded in PostgreSQL (linkedin/helper/email_history.py).
# Passing an explicit history_path to the functions below uses a JSON file instead.
EMAIL_HISTORY_PATH: Path | None = None
EMAIL_HISTORY_WINDOW_DAYS = 30


def email_send_enabled() -> bool:
    """EMAIL_SEND_ENABLED=false in .env turns every run into a preview (nothing is sent)."""
    from ai.settings import env_value, parse_flag

    return parse_flag(env_value("EMAIL_SEND_ENABLED"))


# ============================================================================
# EMAIL REGEX
# ============================================================================

EMAIL_PATTERN = re.compile(
    r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",
    re.IGNORECASE,
)

EMAIL_NUMBER_LINE_PATTERN = re.compile(
    r"^\s*(?:[-*]\s*)?# Emails\s*:\s*(.*)$",
    re.IGNORECASE,
)

# ============================================================================
# ROLE CONFIG
# ============================================================================

@dataclass(frozen=True)
class RoleEmailConfig:
    role_name: str
    role_folder: Path
    email_reply_text_path: Path
    jd_text_path: Path
    attachment_path: Path
    recipients: tuple[str, ...]


# ============================================================================
# COMMON FILE HELPERS
# ============================================================================

def _all_files_with_suffix(folder: Path, suffix: str) -> list[Path]:
    """
    Recursively return files with the requested suffix, case-insensitively.

    Using rglob('*') instead of rglob('*.pdf') keeps suffix matching portable
    when files have uppercase extensions such as .PDF.
    """
    wanted = suffix.casefold()

    return sorted(
        (
            path
            for path in folder.rglob("*")
            if path.is_file() and path.suffix.casefold() == wanted
        ),
        key=lambda path: str(path).casefold(),
    )


def _first_non_empty_line(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_text(encoding="utf-8", errors="replace")

    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped

    return ""


# ============================================================================
# DISCOVER EMAIL REPLY TXT
# ============================================================================

def find_email_reply_text(role_folder: Path) -> Path:
    txt_files = _all_files_with_suffix(role_folder, ".txt")

    if not txt_files:
        raise FileNotFoundError(
            f"No .txt files found in role folder: {role_folder}"
        )

    # Strongest rule: filename contains "email_reply".
    named_candidates = [
        path
        for path in txt_files
        if "email_reply" in path.stem.casefold()
    ]

    # Filename is sufficient; do not require Subject as the first line.
    if len(named_candidates) == 1:
        return named_candidates[0]
    if len(named_candidates) > 1:
        raise RuntimeError(f"Multiple email reply files: {[p.name for p in named_candidates]}")

    # A simple fallback when the generated filename differs.
    fallback = [p for p in txt_files if "reply" in p.stem.casefold()]
    if len(fallback) == 1:
        return fallback[0]
    raise FileNotFoundError(f"Email reply TXT not found or ambiguous in {role_folder}")


# ============================================================================
# DISCOVER JD TXT
# ============================================================================

def find_jd_text(
    role_folder: Path,
    email_reply_text_path: Path,
) -> Path:
    txt_files = [
        path
        for path in _all_files_with_suffix(role_folder, ".txt")
        if path.resolve() != email_reply_text_path.resolve()
    ]

    # Best match: exact jd.txt anywhere inside role folder.
    exact_jd = [
        path for path in txt_files if path.name.casefold() == "jd.txt"
    ]

    if len(exact_jd) == 1:
        return exact_jd[0]

    if len(exact_jd) > 1:
        names = "\n".join(f"  - {path}" for path in exact_jd)
        raise RuntimeError(
            "More than one exact jd.txt file was found:\n"
            f"{names}"
        )

    # Fallback: filename contains "jd", but exclude reply files.
    jd_candidates = [
        path
        for path in txt_files
        if "jd" in path.stem.casefold()
        and "email_reply" not in path.stem.casefold()
        and "reply" not in path.stem.casefold()
    ]

    if len(jd_candidates) == 1:
        return jd_candidates[0]

    if len(jd_candidates) > 1:
        names = "\n".join(f"  - {path}" for path in jd_candidates)
        raise RuntimeError(
            "More than one JD .txt file was found. "
            "Rename the intended source file to exactly 'jd.txt':\n"
            f"{names}"
        )

    raise FileNotFoundError(
        f"Could not find jd.txt in role folder: {role_folder}"
    )


# ============================================================================
# EXTRACT RECIPIENTS FROM "# Emails:"
# ============================================================================

def extract_unique_emails(raw_text: str) -> list[str]:
    emails: list[str] = []
    seen: set[str] = set()

    for match in EMAIL_PATTERN.findall(raw_text or ""):
        email = match.strip()
        key = email.casefold()

        if key in seen:
            continue

        seen.add(key)
        emails.append(email)

    return emails


def extract_recipient_emails_from_jd(jd_path: Path) -> list[str]:
    """
    Extract email addresses ONLY from # Emails: lines.

    Example:
        # Emails: one@example.com, two@example.com, +91...
    """
    text = jd_path.read_text(encoding="utf-8-sig", errors="replace")

    recipients: list[str] = []
    seen: set[str] = set()
    marker_count = 0

    for line in text.splitlines():
        match = EMAIL_NUMBER_LINE_PATTERN.match(line)

        if not match:
            continue

        marker_count += 1
        value_after_marker = match.group(1)

        for email in EMAIL_PATTERN.findall(value_after_marker):
            email = email.strip()
            key = email.casefold()

            if key in seen:
                continue

            seen.add(key)
            recipients.append(email)

    if marker_count == 0:
        print(
            f"⚠️ No '# Emails:' line found in JD file: {jd_path.name}"
        )
    elif not recipients:
        print(
            f"⚠️ '# Emails:' found, but no valid email addresses "
            f"were present in: {jd_path.name}"
        )

    return recipients


# ============================================================================
# DISCOVER CV PDF
# ============================================================================

def find_cv_pdf(role_folder: Path) -> Path:
    """Prefer the new stable CV filename, including the correct `irsad` spelling."""
    pdf_files = _all_files_with_suffix(role_folder, ".pdf")
    candidates = [p for p in pdf_files if "cv" in p.stem.casefold()]
    if not candidates:
        raise FileNotFoundError(f"No CV PDF was found in {role_folder}")
    role = role_folder.name.casefold()
    for wanted in (
        f"md_irsad_cv_{role}",
        "md_irsad_cv",
        f"md_irshad_cv_{role}",  # older alternate spelling
        "md_irshad_cv",
    ):
        matches = [p for p in candidates if p.stem.casefold() == wanted]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise RuntimeError(f"Ambiguous CV filenames: {matches}")
    if len(candidates) == 1:
        return candidates[0]
    raise RuntimeError(
        "More than one CV PDF exists; expected the stable role-specific "
        f"md_irsad_cv_{role}.pdf. Found: {[p.name for p in candidates]}"
    )


# ============================================================================
# BUILD ONE ROLE CONFIG AUTOMATICALLY
# ============================================================================

def discover_role_config(
    role_name: str,
    role_folder: Path,
) -> RoleEmailConfig:
    email_reply_path = find_email_reply_text(role_folder)

    jd_path = find_jd_text(
        role_folder=role_folder,
        email_reply_text_path=email_reply_path,
    )

    cv_path = find_cv_pdf(role_folder)

    recipients = extract_recipient_emails_from_jd(jd_path)

    return RoleEmailConfig(
        role_name=role_name,
        role_folder=role_folder,
        email_reply_text_path=email_reply_path,
        jd_text_path=jd_path,
        attachment_path=cv_path,
        recipients=tuple(recipients),
    )


# ============================================================================
# LOAD EMAIL REPLY
# ============================================================================

def load_email_reply(file_path: str | Path) -> tuple[str, str]:
    """
    Read Subject + body from the role's auto-discovered email reply file.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(
            f"Email reply text file not found: {path}"
        )

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    ).strip()

    if not text:
        raise ValueError(
            f"Email reply text file is empty: {path}"
        )

    lines = text.splitlines()

    # Permit leading To:, blank lines, and arbitrary headers.
    # Address from To: is informational; actual recipients come from the JD.
    subject = ""
    subject_index = None
    for index, line in enumerate(lines):
        match = re.match(r"^\s*(?:\*\*)?Subject\s*:\s*(.*?)(?:\*\*)?\s*$", line, re.IGNORECASE)
        if match:
            subject = match.group(1).strip()
            subject_index = index
            break
    if not subject:
        subject = "Job Application"

    # Strip leading delivery headers, never leak an embedded To: line into body.
    if subject_index is not None:
        body_lines = lines[subject_index + 1:]
    else:
        body_lines = lines[:]
    while body_lines and (not body_lines[0].strip() or re.match(r"^\s*(?:To|From|Cc|Bcc)\s*:", body_lines[0], re.I)):
        body_lines.pop(0)
    from linkedin.helper.cv_facts import without_sender_notes

    body = without_sender_notes("\n".join(body_lines))
    if not body:
        raise ValueError(f"Email body is empty: {path}")

    # Force the first Dear ... greeting to address Recruiter.
    greeting_pattern = re.compile(
        r"^\s*Dear\s+[^,\n]+,\s*$",
        re.IGNORECASE | re.MULTILINE,
    )

    replacement = f"Dear {RECIPIENT_NAME},"

    if greeting_pattern.search(body):
        body = greeting_pattern.sub(
            replacement,
            body,
            count=1,
        )
    else:
        body = f"{replacement}\n\n{body}"

    return subject, body


# ============================================================================
# SETTINGS VALIDATION
# ============================================================================

def validate_sender_settings() -> None:
    if not EMAIL_ADDRESS:
        raise RuntimeError(
            "EMAIL_ADDRESS is missing. Set it as an environment variable."
        )

    if not EMAIL_PASSWORD:
        raise RuntimeError(
            "EMAIL_PASSWORD is missing. Set your Gmail App Password "
            "as an environment variable before running this script."
        )

    if "@" not in EMAIL_ADDRESS:
        raise ValueError(
            f"Invalid EMAIL_ADDRESS: {EMAIL_ADDRESS!r}"
        )


# ============================================================================
# ATTACHMENT
# ============================================================================

def add_attachment_if_exists(
    msg: EmailMessage,
    file_path: str | Path,
) -> bool:
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        print(
            f"⚠️ Attachment skipped. File not found: {path}"
        )
        return False

    mime_type, _ = mimetypes.guess_type(path.name)

    if mime_type:
        main_type, sub_type = mime_type.split("/", 1)
    else:
        main_type, sub_type = (
            "application",
            "octet-stream",
        )

    msg.add_attachment(
        path.read_bytes(),
        maintype=main_type,
        subtype=sub_type,
        filename=path.name,
    )

    return True


# ============================================================================
# BUILD EMAIL
# ============================================================================

def build_message(
    recipient_email: str,
    subject: str,
    body: str,
    attachment_paths: Sequence[str | Path],
) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = recipient_email
    msg.set_content(body)

    for attachment_path in attachment_paths:
        add_attachment_if_exists(
            msg,
            attachment_path,
        )

    return msg


# ============================================================================
# SMTP
# ============================================================================

def open_smtp_connection() -> smtplib.SMTP:
    context = ssl.create_default_context()
    server = smtplib.SMTP(
        SMTP_HOST,
        SMTP_PORT,
        timeout=30,
    )

    try:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(
            EMAIL_ADDRESS,
            EMAIL_PASSWORD,
        )
    except Exception:
        try:
            server.quit()
        except Exception:
            pass

        raise

    return server


# ============================================================================
# CROSS-ROLE RECRUITER EMAIL GUARD
# ============================================================================

def _parse_history_timestamp(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def load_email_send_history(path: str | Path | None = EMAIL_HISTORY_PATH) -> dict:
    """Load the persistent sent-email history; fail closed if it is malformed."""
    if path is None:
        from linkedin.helper.email_history import load_history

        return load_history(EMAIL_HISTORY_WINDOW_DAYS)
    history_path = Path(path)
    if not history_path.exists():
        return {"version": 1, "records": []}
    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            f"Cannot safely read recruiter email history {history_path}: {exc}. "
            "Fix or back up the JSON before sending more emails."
        ) from exc
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise RuntimeError(
            f"Recruiter email history has an invalid structure: {history_path}. "
            "Expected an object containing a records array."
        )
    return data


def find_recent_different_role_send(
    recipient_email: str,
    current_role: str,
    history: dict,
    *,
    now: datetime | None = None,
    window_days: int = EMAIL_HISTORY_WINDOW_DAYS,
) -> dict | None:
    """Return a recent sent record to this recruiter for a DIFFERENT role."""
    current_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    email_key = recipient_email.strip().casefold()
    role_key = current_role.strip().casefold()
    cutoff = current_time - timedelta(days=window_days)
    recent_records: list[dict] = []
    for record in history.get("records", []):
        if not isinstance(record, dict) or str(record.get("status", "sent")).casefold() != "sent":
            continue
        if str(record.get("email", "")).strip().casefold() != email_key:
            continue
        sent_at = _parse_history_timestamp(record.get("sent_at"))
        if sent_at is not None and cutoff <= sent_at <= current_time:
            recent_records.append(record)

    # A same-role repeat is explicitly allowed, even if older legacy history
    # also shows a different role sent to this address in the same window.
    if any(str(record.get("role", "")).strip().casefold() == role_key
           for record in recent_records):
        return None

    return next((record for record in recent_records
                 if str(record.get("role", "")).strip().casefold() != role_key), None)


def find_recent_same_role_send(
    recipient_email: str,
    current_role: str,
    history: dict,
    *,
    now: datetime | None = None,
    window_days: int = EMAIL_HISTORY_WINDOW_DAYS,
) -> dict | None:
    """Return a recent sent record to this recruiter for the SAME role, so a rerun never repeats an e-mail."""
    current_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    key = (recipient_email.strip().casefold(), current_role.strip().casefold())
    for record in history.get("records", []):
        if not isinstance(record, dict) or str(record.get("status", "sent")).casefold() != "sent":
            continue
        if (str(record.get("email", "")).strip().casefold(), str(record.get("role", "")).strip().casefold()) != key:
            continue
        sent_at = _parse_history_timestamp(record.get("sent_at"))
        if sent_at is not None and sent_at >= current_time - timedelta(days=window_days):
            return record
    return None


def record_successful_email(
    recipient_email: str,
    role_name: str,
    subject: str,
    *,
    path: str | Path | None = EMAIL_HISTORY_PATH,
    now: datetime | None = None,
) -> None:
    """Atomically record only a confirmed SMTP send, never a draft or failure."""
    if path is None:
        from linkedin.helper.email_history import record_send

        record_send(recipient_email, role_name, subject, now)
        return
    history_path = Path(path)
    history = load_email_send_history(history_path)
    current_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    history.setdefault("version", 1)
    history.setdefault("records", [])
    history["records"].append({
        "email": recipient_email.strip(),
        "role": role_name.strip(),
        "subject": subject.strip(),
        "sent_at": current_time.isoformat(timespec="seconds"),
        "status": "sent",
    })
    # Keep 90 days for auditability while applying a 30-day cross-role guard.
    keep_after = current_time - timedelta(days=90)
    history["records"] = [
        record for record in history["records"]
        if isinstance(record, dict)
        and (_parse_history_timestamp(record.get("sent_at")) or current_time) >= keep_after
    ]
    history_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = history_path.with_name(history_path.name + ".tmp")
    try:
        temporary.write_text(
            json.dumps(history, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(history_path)
    finally:
        temporary.unlink(missing_ok=True)


# ============================================================================
# SEND ONE ROLE
# ============================================================================

def send_all_emails(
    recipients: Iterable[str],
    subject: str,
    body: str,
    attachment_paths: Sequence[str | Path],
    *,
    role_name: str,
    history_path: str | Path | None = EMAIL_HISTORY_PATH,
) -> tuple[int, int]:
    # De-duplicate case-insensitively: recruiter addresses are not case-sensitive,
    # and the JD may repeat an address with different casing.
    recipient_list: list[str] = []
    seen_recipients: set[str] = set()
    for raw_email in recipients:
        email = str(raw_email or "").strip()
        email_key = email.casefold()
        if email and email_key not in seen_recipients:
            seen_recipients.add(email_key)
            recipient_list.append(email)

    if role_name not in ROLE_FOLDERS:
        raise ValueError(
            f"Unsupported role_name {role_name!r}; expected one of {ROLE_FOLDERS}"
        )

    if not recipient_list:
        print("No valid recipients found. Nothing was sent for this role.")
        return 0, 0

    history = load_email_send_history(history_path)
    eligible_recipients: list[str] = []
    skipped_cross_role = 0
    for email in recipient_list:
        if repeated := find_recent_same_role_send(email, role_name, history):
            print(f"SKIP already sent: {email} received this role on {str(repeated.get('sent_at'))[:10]}.")
            continue
        previous = find_recent_different_role_send(email, role_name, history)
        if previous:
            skipped_cross_role += 1
            print(
                f"SKIP cross-role duplicate: {email} received role "
                f"{previous.get('role')} within the last {EMAIL_HISTORY_WINDOW_DAYS} days; "
                f"current role is {role_name}."
            )
            continue
        eligible_recipients.append(email)

    if not eligible_recipients:
        print(
            f"No emails sent for {role_name}: all {len(recipient_list)} recipient(s) "
            "already received an e-mail in the last 30 days."
        )
        return 0, 0

    if not email_send_enabled():
        print(f"EMAIL_SEND_ENABLED=false: preview only. {len(eligible_recipients)} e-mail(s) for "
              f"{role_name} were NOT sent.")
        return 0, 0

    if history_path is None:
        from linkedin.helper.email_history import check_can_record

        check_can_record()  # a send that cannot be recorded must not happen

    sent_count = 0
    failed_count = 0
    with open_smtp_connection() as server:
        total = len(eligible_recipients)
        for index, email in enumerate(eligible_recipients, start=1):
            print(
                f"[{index}/{total}] Sending email to: "
                f"{RECIPIENT_NAME} <{email}> (role={role_name})"
            )
            try:
                msg = build_message(
                    recipient_email=email,
                    subject=subject,
                    body=body,
                    attachment_paths=attachment_paths,
                )
                server.send_message(msg, from_addr=EMAIL_ADDRESS, to_addrs=[email])
                # Persist immediately after SMTP confirms success. If the history
                # cannot be written, stop rather than continuing unguarded.
                try:
                    record_successful_email(
                        email, role_name, subject, path=history_path
                    )
                except Exception as history_error:
                    raise RuntimeError(
                        f"Email was sent to {email}, but send history could not be saved. "
                        f"Stop automation and repair {history_path or 'PostgreSQL'}: {history_error}"
                    ) from history_error
                sent_count += 1
                print(f"Email sent and history recorded: {email}")
            except smtplib.SMTPRecipientsRefused as exc:
                failed_count += 1
                print(f"Recipient refused for {email}: {exc}")
            except smtplib.SMTPException as exc:
                failed_count += 1
                print(f"SMTP error while sending to {email}: {exc}")
            except OSError as exc:
                failed_count += 1
                print(f"File/network error while sending to {email}: {exc}")
            except RuntimeError:
                # A message may already have been sent; do not proceed to the next
                # recipient when the persistence guard is no longer trustworthy.
                raise
            except Exception as exc:
                failed_count += 1
                print(f"Unexpected error while sending to {email}: {exc}")
            if index < total:
                time.sleep(SEND_DELAY_SECONDS)

    print(f"Cross-role blocked recipients: {skipped_cross_role}")
    return sent_count, failed_count


# ============================================================================
# PROCESS ONE ROLE FOLDER
# ============================================================================

def process_role_folder(
    role_name: str,
    role_folder: Path,
) -> tuple[int, int]:
    print("\n" + "=" * 90)
    print(f"ROLE: {role_name}")
    print(f"Folder: {role_folder}")
    print("=" * 90)

    config = discover_role_config(
        role_name=role_name,
        role_folder=role_folder,
    )

    subject, body = load_email_reply(
        config.email_reply_text_path
    )

    print(
        f"Email reply file : "
        f"{config.email_reply_text_path.name}"
    )
    print(
        f"JD source file   : "
        f"{config.jd_text_path.name}"
    )
    print(
        f"CV attachment    : "
        f"{config.attachment_path.name}"
    )
    print(
        f"Recipients found : "
        f"{len(config.recipients)}"
    )
    print(f"Subject          : {subject}")

    if config.recipients:
        print(
            "Recipients        : "
            + ", ".join(config.recipients)
        )

    return send_all_emails(
        recipients=config.recipients,
        subject=subject,
        body=body,
        attachment_paths=[config.attachment_path],
        role_name=role_name,
    )


# ============================================================================
# MAIN DAILY-FOLDER AUTOMATION
# ============================================================================

def main(folder_path: str | Path) -> None:
    r"""
    Process every supported role folder inside one daily folder.

    Example:
        main(
            r"job_profile\specific\company\2026-09-17"
        )
    """
    from linkedin.helper.email_history import single_sender

    with single_sender():
        _send_daily_folder(folder_path)


def _send_daily_folder(folder_path: str | Path) -> None:
    if email_send_enabled():
        validate_sender_settings()

    daily_folder = Path(folder_path).expanduser()

    if not daily_folder.exists():
        raise FileNotFoundError(
            f"Daily folder does not exist: {daily_folder}"
        )

    if not daily_folder.is_dir():
        raise NotADirectoryError(
            f"folder_path is not a directory: {daily_folder}"
        )

    print("=" * 90)
    print("AUTOMATED DAILY JOB EMAIL SENDER")
    print(f"Daily folder: {daily_folder.resolve()}")
    print("=" * 90)

    total_sent = 0
    total_failed = 0
    processed_roles = 0
    skipped_missing_roles = 0
    configuration_failed_roles = 0

    for role_name in ROLE_FOLDERS:
        role_folder = daily_folder / role_name

        if not role_folder.exists():
            print(
                f"\n⏭️  Folder not present, skipping: "
                f"{role_name}"
            )
            skipped_missing_roles += 1
            continue

        if not role_folder.is_dir():
            print(
                f"\n⚠️ Expected a folder but found something else, "
                f"skipping: {role_folder}"
            )
            configuration_failed_roles += 1
            continue

        try:
            sent_count, failed_count = process_role_folder(
                role_name=role_name,
                role_folder=role_folder,
            )

            processed_roles += 1
            total_sent += sent_count
            total_failed += failed_count

        except Exception as exc:
            configuration_failed_roles += 1

            print(
                f"\n❌ Could not process role folder: "
                f"{role_name}"
            )
            print(
                f"Reason: {type(exc).__name__}: {exc}"
            )

            # Continue with the next role folder instead of stopping
            # the entire daily run.
            continue

    print("\n" + "=" * 90)
    print("DAILY EMAIL AUTOMATION COMPLETED")
    print(f"Processed role folders : {processed_roles}")
    print(
        f"Missing role folders   : "
        f"{skipped_missing_roles}"
    )
    print(
        f"Role config failures   : "
        f"{configuration_failed_roles}"
    )
    print(f"Emails sent            : {total_sent}")
    print(f"Email send failures    : {total_failed}")
    print("=" * 90)
    if configuration_failed_roles or total_failed:
        raise RuntimeError(f"{configuration_failed_roles} role folder(s) and {total_failed} e-mail(s) failed; "
                           f"{total_sent} sent. See the log. A rerun sends only what is missing.")


# ============================================================================
# COMMAND LINE
# ============================================================================

if __name__ == "__main__":
    from datetime import datetime
    today_date = datetime.now().strftime("%Y-%m-%d")
    folder_path = f"job_profile/specific/company/{today_date}"
    
    main(folder_path)
