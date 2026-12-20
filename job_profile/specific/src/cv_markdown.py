"""Read a CV Markdown file into simple blocks. Both templates (PDF and DOCX) use only this parser."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import NamedTuple

# Sections shown in the left column of the two-column template.
SIDEBAR_SECTIONS = ("TECHNICAL SKILLS", "SKILLS", "EDUCATION", "CERTIFICATION", "LANGUAGES", "TARGET ROLES")

_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_INLINE = re.compile(r"\*\*(.+?)\*\*|(?<![\w*])\*([^*]+)\*(?![\w*])")
_ICONS = re.compile("[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u200D\u25A0]")


class Run(NamedTuple):
    text: str
    bold: bool = False
    italic: bool = False
    url: str = ""


class Block(NamedTuple):
    kind: str  # subheading | meta | label | bullet | category | body
    text: str


@dataclass
class Section:
    title: str
    blocks: list[Block] = field(default_factory=list)

    @property
    def in_sidebar(self) -> bool:
        return self.title.upper().startswith(SIDEBAR_SECTIONS)


@dataclass
class CV:
    name: str = ""
    headline: str = ""
    contact: str = ""
    sections: list[Section] = field(default_factory=list)


def plain(text: str) -> str:
    """Heading text without Markdown marks."""
    return text.replace("**", "").replace("__", "").strip().strip("#").strip()


def inline_runs(text: str) -> list[Run]:
    """Split **bold**, *italic* and [links](url) into styled runs."""
    runs: list[Run] = []

    def styled(part: str) -> None:
        position = 0
        for match in _INLINE.finditer(part):
            if match.start() > position:
                runs.append(Run(part[position:match.start()]))
            runs.append(Run(match[1], bold=True) if match[1] else Run(match[2], italic=True))
            position = match.end()
        if position < len(part):
            runs.append(Run(part[position:]))

    position = 0
    for match in _LINK.finditer(text):
        styled(text[position:match.start()])
        runs.append(Run(plain(match[1]), url=match[2]))
        position = match.end()
    styled(text[position:])
    return [run._replace(text=run.text.replace("**", "")) for run in runs]


def _body_block(line: str, section: Section) -> Block:
    if line.startswith(("- ", "* ", "• ", "✓ ")):
        return Block("bullet", line[2:].strip())
    if re.fullmatch(r"\*[^*].*[^*]\*", line):
        return Block("meta", line.strip("*"))
    if re.fullmatch(r"(\*\*)?[^*|.]{3,40}:(\*\*)?", line):  # e.g. Key Contributions:
        return Block("label", plain(line))
    if re.match(r"\*\*(Client|Company|Period|Role):\*\*", line):
        return Block("meta", line.replace("**", ""))
    if section.in_sidebar and re.match(r"\*\*[^*]+\*\*\s*\S", line):
        return Block("category", line)
    return Block("body", line)


def parse_cv(markdown: str) -> CV:
    text = re.sub(r"<!--.*?-->", "", markdown, flags=re.DOTALL).replace("\r\n", "\n")
    cv = CV()
    section: Section | None = None
    for raw in text.split("\n"):
        line = raw.strip()
        if line[:2] not in ("✓ ", "• "):
            line = _ICONS.sub("", line).strip()
        if not line or re.fullmatch(r"[-*_]{3,}", line):
            continue
        if line.startswith("### ") or line.startswith("#### "):
            if section:
                section.blocks.append(Block("subheading", plain(line.lstrip("#"))))
        elif line.startswith("## "):
            section = Section(plain(line[3:]))
            cv.sections.append(section)
        elif line.startswith("# "):
            cv.name = cv.name or plain(line[2:])
        elif section is None:
            if not cv.headline and line.startswith("**"):
                cv.headline = plain(line)
            else:
                cv.contact = f"{cv.contact} | {line}" if cv.contact else re.sub(r"\s+", " ", line)
        else:
            section.blocks.append(_body_block(line, section))
    if not cv.name or not cv.sections:
        raise ValueError("CV Markdown needs a '# NAME' line and '## SECTION' headings")
    return cv
