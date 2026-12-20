"""AI configuration: provider order and switches (.env), models and selectors (config/ai_provider_settings.json).

API keys are never returned or logged from here.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from dotenv import dotenv_values, load_dotenv

from ai.errors import AIConfigurationError, FailureType

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"
SETTINGS_PATH = PROJECT_ROOT / "config" / "ai_provider_settings.json"
load_dotenv(ENV_PATH)

OP_GROUP_JOBS = "group_jobs"
OP_CV_MATCH = "cv_match"
OP_CV_GENERATE = "cv_generate"

# Fixed order. A provider runs only when its .env flag is true (unset counts as true).
PROVIDER_FLAGS = {
    "claude_web": "USE_CLAUDE_WEB",
    "chatgpt_web": "USE_CHATGPT_WEB",
    "claude_api": "USE_CLAUDE_API",
    "chatgpt_api": "USE_CHATGPT_API",
    "cohere_api": "USE_COHERE_API",
}
PROVIDER_PRIORITY = tuple(PROVIDER_FLAGS)
PROVIDER_KINDS = {name: "web" if name.endswith("_web") else "api" for name in PROVIDER_PRIORITY}

# Optional Claude Project per task. Empty = a normal new chat.
CLAUDE_PROJECT_ENVS = {
    OP_GROUP_JOBS: "CLAUDE_GROUP_JOBS_PROJECT_URL",
    OP_CV_MATCH: "CLAUDE_CV_MATCH_PROJECT_URL",
    OP_CV_GENERATE: "CLAUDE_CV_GENERATOR_PROJECT_URL",
}
CLAUDE_NEW_CHAT_URL = "https://claude.ai/new"

PROJECT_UNAVAILABLE_MARKERS = (
    "this project couldn't be found",
    "this project couldn’t be found",
    "this project could not be found",
    "project not found",
    "this project has been deleted",
    "you don't have access to this project",
    "you don’t have access to this project",
)

DEFAULT_RETRY = {
    "api_max_retries": 2,
    "web_max_retries": 0,
    "initial_delay_seconds": 2.0,
    "max_delay_seconds": 10.0,
}


def env_value(name: str) -> str:
    """Root .env first (re-read every call, so edits need no restart), then the process environment."""
    file_values = dotenv_values(ENV_PATH)
    if name in file_values:
        return (file_values[name] or "").strip()
    return os.getenv(name, "").strip()


def parse_flag(value: str | None, default: bool = True) -> bool:
    if value is None or not value.strip():
        return default
    return value.strip().casefold() in {"1", "true", "yes", "on"}


def claude_web_url(operation: str) -> str:
    """The Claude Project configured for this task, else a normal new chat."""
    env_var = CLAUDE_PROJECT_ENVS.get(operation, "")
    url = env_value(env_var) if env_var else ""
    if not url:
        return CLAUDE_NEW_CHAT_URL
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "claude.ai":
        raise AIConfigurationError(f"{env_var} must be a https://claude.ai/... URL. Fix it in {ENV_PATH}.",
                                   failure_type=FailureType.MISSING_CONFIGURATION, details={"env_var": env_var})
    return url


def strip_comments(mapping: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in mapping.items() if not k.startswith("_")}


def load_ai_config() -> dict[str, Any]:
    """{"flags", "retry", "timeout_seconds", "providers", "web_unavailable_markers"}"""
    raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    return {
        "flags": {name: parse_flag(env_value(var)) for name, var in PROVIDER_FLAGS.items()},
        "retry": {**DEFAULT_RETRY, **strip_comments(raw.get("retry", {}))},
        "timeout_seconds": float(env_value("JOBBOT_AI_TIMEOUT_SECONDS") or raw.get("timeout_seconds", 900)),
        "providers": raw.get("providers", {}),
        "web_unavailable_markers": [m.casefold() for m in raw.get("web_unavailable_markers", [])],
    }


def provider_settings(config: dict[str, Any], provider: str) -> dict[str, Any]:
    return {
        **config["providers"].get(provider, {}),
        "timeout_seconds": config["timeout_seconds"],
        "markers": config["web_unavailable_markers"],
    }
