"""One JD on demand: reuse a good CV or generate a new one, apart from the daily run.

    python -m linkedin.helper.on_demand --role aiengineer --jd-file C:\\path\\to\\jd.txt [--tag infosys]

Files go to company/<date>/ondemand_<role>[_<tag>]/. The daily role folders are never touched and the
e-mail sender never reads on-demand folders.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from ai.errors import InputValidationError
from ai.schemas import ROLES
from linkedin.db import init_db
from linkedin.helper.ai_cv_generator import generate_folder
from linkedin.helper.ai_cv_match import match_folder
from linkedin.helper.common import day_folder, jd_path, read_jd, sha256, write_text
from linkedin.helper.cv_package import is_current
from utils.run_date import cli_date, resolve_run_date

_TAG = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")
MAX_JD_CHARS = 200_000


def main(role: str, jd_text: str, tag: str = "", run_date: str | None = None, force: bool = False) -> dict:
    run_date = resolve_run_date(run_date)
    if role not in ROLES:
        raise InputValidationError(f"Unknown role {role!r}. Use: {', '.join(ROLES)}")
    if tag and not _TAG.fullmatch(tag):
        raise InputValidationError("tag may contain only a-z, 0-9 and '-' (at most 41 characters)")
    if not 200 <= len(" ".join(jd_text.split())) <= MAX_JD_CHARS:
        raise InputValidationError(f"The JD needs between 200 and {MAX_JD_CHARS} characters")
    init_db()
    folder = day_folder(run_date) / (f"ondemand_{role}_{tag}" if tag else f"ondemand_{role}")
    write_text(jd_path(folder, role), jd_text)
    jd = read_jd(jd_path(folder, role))
    if not force and is_current(folder, role, run_date, sha256(jd)):
        return {"folder": str(folder), "role": role, "status": "ALREADY_DONE"}
    match = match_folder(folder, role, run_date, jd, force)
    if match["status"] == "MATCHED":
        return {**match, "folder": str(folder)}
    return {**generate_folder(folder, role, run_date, jd, force), "folder": str(folder), "match": match}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--role", required=True, choices=ROLES)
    parser.add_argument("--jd-file", required=True, type=Path)
    parser.add_argument("--tag", default="")
    parser.add_argument("--date", type=cli_date)
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()
    print(json.dumps(main(options.role, options.jd_file.read_text(encoding="utf-8-sig"), options.tag, options.date,
                          options.force), indent=2, ensure_ascii=False))
