"""Build the CV PDF and DOCX from each CV Markdown file, in ONE template for every role.

The template is CV_TEMPLATE in the root .env: single-column or two-column.

    python job_profile/specific/src/build_cvs.py                    # today's folder
    python job_profile/specific/src/build_cvs.py --date 2026-12-02
    python job_profile/specific/src/build_cvs.py path/to/md_irsad_cv_aiengineer.md
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
PROJECT_ROOT = SRC.parents[2]
for folder in (SRC, PROJECT_ROOT):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from dotenv import dotenv_values  # noqa: E402

from cv_docx import build_docx  # noqa: E402
from cv_markdown import parse_cv  # noqa: E402
from cv_pdf import build_pdf, word_scale  # noqa: E402

TEMPLATES = ("single-column", "two-column")


def cv_template() -> str:
    """Read from .env on every call, so a change needs no restart."""
    value = dotenv_values(PROJECT_ROOT / ".env").get("CV_TEMPLATE") or os.getenv("CV_TEMPLATE") or TEMPLATES[0]
    value = value.strip().casefold().replace("_", "-")
    if value not in TEMPLATES:
        raise ValueError(f"CV_TEMPLATE={value!r} in .env is not valid. Use one of: {', '.join(TEMPLATES)}")
    return value


def build_cv(markdown: Path, template: str | None = None) -> tuple[Path, Path]:
    """Write <name>.pdf and <name>.docx next to the Markdown file."""
    template = template or cv_template()
    cv = parse_cv(markdown.read_text(encoding="utf-8-sig"))
    pdf, docx = markdown.with_suffix(".pdf"), markdown.with_suffix(".docx")
    new_pdf, new_docx = markdown.with_suffix(".pdf.tmp"), markdown.with_suffix(".docx.tmp")
    try:
        scale = build_pdf(cv, new_pdf, template)
        build_docx(cv, new_docx, template, word_scale(cv, template))
        new_pdf.replace(pdf)
        new_docx.replace(docx)
    finally:
        new_pdf.unlink(missing_ok=True)
        new_docx.unlink(missing_ok=True)
    print(f"[cv] {markdown.parent.name}: {pdf.name} + {docx.name} ({template}, font scale {scale})", flush=True)
    return pdf, docx


def build_day(run_date: str) -> int:
    folder = PROJECT_ROOT / "job_profile" / "specific" / "company" / run_date
    files = sorted(folder.glob("*/md_irsad_cv_*.md"))
    if not files:
        raise FileNotFoundError(f"No md_irsad_cv_*.md found in {folder}")
    template = cv_template()
    for markdown in files:
        build_cv(markdown, template)
    return len(files)


if __name__ == "__main__":
    from utils.run_date import cli_date, resolve_run_date

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("markdown", nargs="?", type=Path)
    parser.add_argument("--date", type=cli_date)
    options = parser.parse_args()
    if options.markdown:
        build_cv(options.markdown.resolve())
    else:
        build_day(resolve_run_date(options.date))
