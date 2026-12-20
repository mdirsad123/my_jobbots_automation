"""Keep statements about past work inside the candidate profile.

Weaker models like to attach a skill from the skills list (LLM APIs, RAG concepts, agents ...) to a real project.
Such a bullet is removed from the CV, and replaced by a real profile bullet in the e-mail.
"""

from __future__ import annotations

import re

EMAIL_TITLES = {"pythondeveloper": "Python Developer", "dataengineer": "Data Engineer", "aiengineer": "AI Engineer",
                "fintech_algotrading": "Python Developer (FinTech / AlgoTrading)"}
_WORD = re.compile(r"[a-z0-9+#]+")
_BLOCK = re.compile(r"(?m)^### (.+)$")
_AI_WORDS = {"ai", "ml", "llm", "genai", "rag", "agent", "agentic", "langchain", "langgraph", "chatbot", "embedding"}
# Ordinary words that also occur in the skills list; they prove nothing either way.
_PLAIN_WORDS = {"analytics", "assisted", "code", "concepts", "databases", "express", "frontend", "gateway",
                "next", "node", "notebook", "pre", "preparation", "programming", "skills", "technical",
                "tools", "ui", "ux", "api", "crud"}
# Claims that raise a skill above what the profile says, wherever they stand in the e-mail.
_INFLATED = re.compile(r"(?i)\bRAG\b(?![ -]concepts?\b)|\bagents?\b|\bagentic\b|\bproduction[- ]grade\b|"
                       r"\bLLM[- ](?:powered|based|driven)\b|\bfine[- ]tun")


def words(text: str) -> set[str]:
    found = set(_WORD.findall(text.casefold()))
    return found | {word.rstrip("s") for word in found}


def section(markdown: str, title: str) -> str:
    match = re.search(rf"(?ms)^## \**(?:SELECTED )?{title}\b.*?(?=^## (?!#)|\Z)", markdown)
    return match[0] if match else ""


def blocks(markdown: str) -> dict[str, str]:
    """{job or project heading: its text}"""
    text = section(markdown, "PROFESSIONAL EXPERIENCE") + "\n" + section(markdown, "PROJECTS")
    parts = _BLOCK.split(text)
    return dict(zip(parts[1::2], parts[2::2]))


def heading_key(heading: str) -> str:
    return " ".join(re.split(r"\s[–—-]\s|\s\|\s", heading.replace("*", ""))[0].casefold().split())


def skills_without_work(profile: str) -> set[str]:
    """Skill words that no job or project of the profile mentions."""
    worked = words("\n".join(f"{heading}\n{text}" for heading, text in blocks(profile).items()))
    skills = words(section(profile, "TECHNICAL SKILLS")) | _AI_WORDS
    return {word for word in skills - worked - words(" ".join(_PLAIN_WORDS)) if len(word) > 1 and not word.isdigit()}


def unproven_claim(bullet: str, unproven: set[str], profile_words: set[str]) -> bool:
    """A skill without work behind it, or a named tool (capital letter inside the sentence) the profile lacks."""
    names = re.findall(r"(?<!^)\b[A-Z][\w+#]*", re.sub(r"^\s*[-*•]\s*\W*\w+", "x", bullet))
    return bool(words(bullet) & unproven) or any(
        word not in profile_words | _PLAIN_WORDS and word.rstrip("s") not in profile_words
        for name in names for word in _WORD.findall(name.casefold()))


def clean_cv_work(cv: str, profile: str) -> tuple[str, list[str]]:
    """Remove bullets and tech-stack items that attach a skill to work the profile does not connect it with."""
    unproven, profile_words = skills_without_work(profile), words(profile)
    known = {heading_key(heading): words(heading + text) for heading, text in blocks(profile).items()}
    removed, lines, inside, block = [], [], False, None
    for line in cv.splitlines():
        if line.startswith("## "):
            inside, block = bool(re.match(r"## \**(?:SELECTED )?(?:PROFESSIONAL EXPERIENCE|PROJECTS)\b", line)), None
        elif line.startswith("### "):
            block = known.get(heading_key(line[4:]))
        elif inside and re.match(r"\s*[-*] ", line) and unproven_claim(line, unproven, profile_words):
            removed.append(line.strip())
            continue
        elif inside and block and line.startswith("**Tech Stack:**"):
            items = [item.strip() for item in line.split(":**", 1)[1].split("|")]
            kept = [item for item in items if set(_WORD.findall(item.casefold())) <= block]
            removed += [item for item in items if item not in kept]
            line = f"**Tech Stack:** {' | '.join(kept)}"
        lines.append(line)
    return "\n".join(lines), removed


def real_bullets(markdown: str) -> list[str]:
    """Work bullets of a CV, results with numbers first."""
    found = [line.strip() for text in blocks(markdown).values() for line in text.splitlines()
             if re.match(r"\s*- ", line)]
    return sorted(found, key=lambda line: not re.search(r"\b\d{2,}", line))


def intro(profile: str) -> str:
    summary = " ".join(section(profile, "PROFESSIONAL SUMMARY").split("\n", 1)[-1].replace("*", "").split())
    return f"I am a {summary.split('. ')[0].rstrip('.')}."


def standard_email(role: str, cv: str, profile: str) -> str:
    """A general e-mail made only of profile and CV text."""
    phone = re.search(r"\+\d[\d\- ]{8,}\d", profile)[0]
    address = re.search(r"[\w.%+\-]+@[\w.\-]+\.[A-Za-z]{2,}", profile)[0]
    name = re.search(r"(?m)^# \**([^*\n]+)", profile)[1].strip().title()
    return "\n".join([f"Subject: Application for {EMAIL_TITLES[role]}", "", "Dear Hiring Team,", "",
                      f"I would like to apply for the {EMAIL_TITLES[role]} position. {intro(profile)}", "",
                      *real_bullets(cv)[:3], "", "Please find my updated CV attached. I would welcome the opportunity "
                      "to discuss how my experience fits your requirements.", "", "Best regards,", name, phone, address])


def is_general_email(email: str, profile: str, jd: str) -> bool:
    """False when the e-mail was written for one employer: it may go to every recruiter of the day."""
    addresses = {item.casefold() for item in re.findall(r"[\w.%+\-]+@[\w.\-]+\.[A-Za-z]{2,}", email)}
    companies = re.findall(r"(?m)^## Job \d+:[^|\n]*\|\s*(.+?)\s*$", jd)
    folded = " ".join(email.casefold().split())
    return (email.lstrip().startswith("Subject:")
            and all(address in profile.casefold() for address in addresses)
            and not any(len(name) > 3 and re.search(rf"\b{re.escape(name.casefold())}\b", folded)
                        for name in companies)
            and not re.search(r"(?m)^Subject:.*(?:\s[–—-]\s|\bat\s|@)", email))


def without_sender_notes(email: str) -> str:
    """Drop paragraphs that the AI wrote for the sender, such as 'Note for sender: customize the employer'."""
    note = re.compile(r"\W*note(\s+(for|to)\s+(the\s+)?sender\b|\s*:.*\b(customi[sz]e|template|draft|placeholder)\b)",
                      re.IGNORECASE | re.DOTALL)
    return "\n\n".join(part for part in re.split(r"\n\s*\n", email.strip()) if not note.match(part))


def clean_email(email: str, profile: str) -> tuple[str, list[str]]:
    """Replace unproven bullets and inflated paragraphs of the cover e-mail by text from the profile."""
    unproven, profile_words = skills_without_work(profile), words(profile)
    real, safe_intro = real_bullets(profile), intro(profile)
    removed, lines = [], []
    for line in email.splitlines():
        bullet = re.match(r"\s*[-*•] ", line)
        if bullet and (unproven_claim(line, unproven, profile_words) or _INFLATED.search(line)):
            removed.append(line.strip())
            line = next((item for item in real if item not in lines and item not in email), None)
        elif not bullet and not line.casefold().startswith("subject:") and _INFLATED.search(line):
            removed.append(line.strip())
            line = safe_intro if safe_intro not in lines else None
        if line is not None:
            lines.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)), removed
