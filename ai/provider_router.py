"""The one place where providers are chosen, retried and replaced.

    execute_ai_task(request, validator=check) -> {"data", "provider", "model", "attempts", ...}

Order: Claude Web -> ChatGPT Web -> Claude API -> ChatGPT API -> Cohere API. A provider whose
USE_* flag is false is never called.

* Temporary API problems (rate limit, 5xx, network): retry the same provider, then move on.
* Unusable answer (bad JSON, failed check): an API provider gets one more try and is told what
  was wrong, then the next provider is used.
* Wrong input, configuration or code: stop, because another provider would not help.
* Nobody succeeded: AllProvidersUnavailableError. The caller has not written any file yet.
"""

from __future__ import annotations

import random
import time
import uuid
from dataclasses import replace
from typing import Any, Callable

from ai.errors import (
    AIConfigurationError, AllProvidersUnavailableError, ApplicationError, FailureType, JobBotAIError,
    OutputValidationError, ProviderUnavailableError,
)
from ai.observability import log_attempt, logger, redact
from ai.provider_result import AIRequest, make_attempt
from ai.providers.anthropic_api import call_claude_api
from ai.providers.chatgpt_web import call_chatgpt_web
from ai.providers.claude_web import call_claude_web
from ai.providers.cohere_api import call_cohere_api
from ai.providers.openai_api import call_openai_api
from ai.settings import PROVIDER_FLAGS, PROVIDER_KINDS, PROVIDER_PRIORITY, load_ai_config, provider_settings
from ai.validators import validate_schema

ProviderFunction = Callable[[AIRequest, dict], dict]
Validator = Callable[[Any], Any]

PROVIDER_FUNCTIONS: dict[str, ProviderFunction] = {
    "claude_web": call_claude_web,
    "chatgpt_web": call_chatgpt_web,
    "claude_api": call_claude_api,
    "chatgpt_api": call_openai_api,
    "cohere_api": call_cohere_api,
}


def backoff_seconds(attempt: int, error: ProviderUnavailableError, retry: dict[str, Any]) -> float:
    """2s, 4s, ... (capped), honouring retry-after, plus up to 25% jitter."""
    cap = float(retry["max_delay_seconds"])
    delay = min(cap, max(float(retry["initial_delay_seconds"]) * 2 ** (attempt - 1),
                         float(error.retry_after_seconds or 0)))
    return delay * (1 + 0.25 * random.random())


def with_feedback(request: AIRequest, error: OutputValidationError) -> AIRequest:
    """The same request plus what was wrong with the previous answer."""
    problems = error.details.get("schema_errors") or error.details.get("problems") or [str(error)]
    listed = "\n".join(f"- {problem}" for problem in problems[:15])
    return replace(request, user_prompt=f"{request.user_prompt}\n\nYOUR PREVIOUS ANSWER WAS REJECTED:\n{listed}\n"
                                        "Return the complete corrected JSON object.")


def try_provider(name: str, request: AIRequest, *, function: ProviderFunction, config: dict[str, Any],
                 validator: Validator | None, run_id: str, attempts: list[dict],
                 sleep: Callable[[float], None]) -> dict[str, Any] | None:
    """The validated result, or None when the next provider should be tried."""
    is_api = PROVIDER_KINDS[name] == "api"
    settings = provider_settings(config, name)
    retries_left = int(config["retry"]["api_max_retries" if is_api else "web_max_retries"])
    corrections_left = 1 if is_api else 0
    attempt = 0

    def record(outcome: str, started: float, error: Exception | None = None, model: str | None = None) -> None:
        failure = getattr(error, "failure_type", None) or (FailureType.APPLICATION_ERROR if error else None)
        details = getattr(error, "details", {}) or {}
        problems = details.get("schema_errors") or details.get("problems") or []
        message = "; ".join([str(error), *map(str, problems[:5])]) if error else None
        entry = make_attempt(run_id=run_id, operation=request.operation, provider=name, attempt=attempt,
                             result=outcome, duration_ms=int((time.monotonic() - started) * 1000),
                             failure_type=failure, error=redact(message) if message else None,
                             context={**request.log_context, "model": model or ""})
        attempts.append(entry)
        log_attempt(entry)

    while True:
        attempt += 1
        started = time.monotonic()
        try:
            result = function(request, settings)
            if request.output_schema is not None:
                validate_schema(result["data"], request.output_schema, operation=request.operation, provider=name)
            if validator is not None:
                result["data"] = validator(result["data"])
        except ProviderUnavailableError as exc:
            if exc.retryable and retries_left > 0:
                retries_left -= 1
                record("RETRY", started, exc)
                sleep(backoff_seconds(attempt, exc, config["retry"]))
                continue
            record("SKIPPED" if exc.failure_type == FailureType.NOT_CONFIGURED else "FALLBACK", started, exc)
            return None
        except OutputValidationError as exc:
            if corrections_left > 0 and exc.failure_type == FailureType.OUTPUT_VALIDATION:
                corrections_left -= 1
                record("RETRY", started, exc)
                request = with_feedback(request, exc)
                continue
            record("FALLBACK", started, exc)
            return None
        except JobBotAIError as exc:
            record("FALLBACK" if exc.fallback_allowed else "FAILED", started, exc)
            if exc.fallback_allowed:
                return None
            raise
        except Exception as exc:  # a bug in our code: report it, do not hide it behind a fallback
            record("FAILED", started, exc)
            raise ApplicationError(f"{request.operation}: {type(exc).__name__} in {name}: {exc}",
                                   provider=name) from exc
        record("SUCCESS", started, model=result.get("model"))
        return result


def execute_ai_task(request: AIRequest, *, validator: Validator | None = None,
                    config: dict[str, Any] | None = None,
                    functions: dict[str, ProviderFunction] | None = None,
                    sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    config = config or load_ai_config()
    functions = functions or PROVIDER_FUNCTIONS
    enabled = [name for name in PROVIDER_PRIORITY if config["flags"].get(name)]
    if not enabled:
        raise AIConfigurationError(f"No AI provider is enabled. Set one of {', '.join(PROVIDER_FLAGS.values())} "
                                   "to true in .env.")
    run_id = uuid.uuid4().hex[:12]
    attempts: list[dict] = []
    for name in enabled:
        logger.info("ai_task run=%s operation=%s provider=%s", run_id, request.operation, name)
        result = try_provider(name, request, function=functions[name], config=config, validator=validator,
                              run_id=run_id, attempts=attempts, sleep=sleep)
        if result is not None:
            return {"run_id": run_id, "operation": request.operation, "provider": name, "data": result["data"],
                    "model": result.get("model"), "handoff": result["handoff"], "attempts": attempts}
    raise AllProvidersUnavailableError(request.operation, attempts)
