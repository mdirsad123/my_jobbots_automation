"""JSON schemas of the three AI tasks, in the strict subset every provider accepts.

Every object lists all its properties in "required" and forbids extra ones.
ai.validators.validate_schema applies the same schemas to browser answers.
"""

from __future__ import annotations

from typing import Any

ROLES = ["pythondeveloper", "dataengineer", "aiengineer", "fintech_algotrading"]
EXCLUSIONS = ["excluded_non_hiring", "excluded_experience", "excluded_market", "excluded_unrelated"]


def _obj(properties: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


_STR = {"type": "string"}
_SCORE = {"type": "integer", "minimum": 0, "maximum": 100}
_STR_LIST = {"type": "array", "items": _STR}

# The model only labels job ids. Python writes the role files with the untouched JD text.
GROUP_JOBS_SCHEMA = _obj({
    "assignments": {"type": "array", "items": _obj({
        "job_id": _STR,
        "category": {"type": "string", "enum": [*ROLES, *EXCLUSIONS]},
        "location": _STR,
        "reason": _STR,
    })},
})

# One answer for all roles of the day. The model gives scores. Python decides MATCHED / NOT_MATCHED.
CV_MATCH_SCHEMA = _obj({
    "matches": {"type": "array", "items": _obj({
        "role": {"type": "string", "enum": ROLES},
        "best_candidate_cv_id": _STR,
        "jd_match_score": _SCORE,
        "ats_compatibility_score": _SCORE,
        "critical_requirements_missing": _STR_LIST,
        "explanation": _STR,
    })},
})

# Text only. Python builds the PDF and DOCX from cv_markdown.
CV_GENERATE_SCHEMA = _obj({
    "cv_markdown": _STR,
    "email_reply_text": _STR,
    "interview_prep_markdown": _STR,
})
