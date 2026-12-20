"""Cohere API provider (USE_COHERE_API), the last fallback.

REST call to /v2/chat with a JSON schema. The keys COHERE_API_KEY, COHERE_API_KEY2
and COHERE_API_KEY3 are tried in turn when one is rate limited or rejected.
"""

from __future__ import annotations

import os
from typing import Any

import requests

from ai.errors import (
    FailureType, InvalidRequestError, OutputValidationError, ProviderUnavailableError, provider_not_configured,
)
from ai.json_utils import parse_json_object
from ai.provider_result import AIRequest, make_result
from ai.validators import provider_schema

PROVIDER = "cohere_api"
URL = "https://api.cohere.com/v2/chat"
KEY_NAMES = ("COHERE_API_KEY", "COHERE_API_KEY2", "COHERE_API_KEY3")


def cohere_keys() -> list[str]:
    return list(dict.fromkeys(key for name in KEY_NAMES if (key := os.getenv(name, "").strip())))


def build_cohere_request(request: AIRequest, settings: dict[str, Any]) -> dict[str, Any]:
    body: dict[str, Any] = {
        "model": os.getenv(settings["model_env"], "").strip() or settings["default_model"],
        "messages": [{"role": "system", "content": request.system_prompt},
                     {"role": "user", "content": request.user_prompt}],
        "max_tokens": request.max_output_tokens,
        "temperature": 0.2,
    }
    if budget := settings.get("thinking_token_budget"):  # only reasoning models accept this
        body["thinking"] = {"type": "enabled", "token_budget": int(budget)}
    if request.output_schema is not None:
        body["response_format"] = {"type": "json_object", "schema": provider_schema(request.output_schema)}
    return body


def error_from_response(response: requests.Response) -> Exception:
    status, message = response.status_code, response.text[:400]
    if status == 429:
        quota = "trial" in message.casefold() or "month" in message.casefold()
        return ProviderUnavailableError(
            message, provider=PROVIDER, status_code=status, retryable=not quota,
            failure_type=FailureType.QUOTA_EXHAUSTED if quota else FailureType.RATE_LIMIT)
    if status in (401, 402, 403):
        return ProviderUnavailableError(message, failure_type=FailureType.AUTH, provider=PROVIDER,
                                        retryable=False, status_code=status)
    if status >= 500 or status == 408:
        return ProviderUnavailableError(message, failure_type=FailureType.SERVER_ERROR, provider=PROVIDER,
                                        status_code=status)
    return InvalidRequestError(f"Cohere rejected the request (HTTP {status}): {message}", provider=PROVIDER)


def post_with_keys(body: dict[str, Any], timeout: float) -> dict[str, Any]:
    keys = cohere_keys()
    if not keys:
        raise provider_not_configured("COHERE_API_KEY is not set.", PROVIDER)
    error: Exception | None = None
    for key in keys:
        try:
            response = requests.post(URL, json=body, timeout=(15, timeout),
                                     headers={"Authorization": f"Bearer {key}"})
        except requests.Timeout as exc:
            raise ProviderUnavailableError(str(exc), failure_type=FailureType.TIMEOUT, provider=PROVIDER,
                                           retryable=False) from exc
        except requests.RequestException as exc:
            raise ProviderUnavailableError(str(exc), failure_type=FailureType.NETWORK, provider=PROVIDER) from exc
        if response.ok:
            return response.json()
        error = error_from_response(response)
        if response.status_code not in (401, 402, 403, 429):
            break  # another key would give the same answer
    raise error


def call_cohere_api(request: AIRequest, settings: dict[str, Any]) -> dict[str, Any]:
    body = build_cohere_request(request, settings)
    # Now and then the model repeats itself until the limit; a second, slightly freer sample normally ends well.
    for temperature in (body["temperature"], 0.5):
        reply = post_with_keys({**body, "temperature": temperature}, float(settings["timeout_seconds"]))
        finish = str(reply.get("finish_reason", "")).upper()
        if finish != "MAX_TOKENS":
            break
    if finish == "MAX_TOKENS":
        raise OutputValidationError(f"Cohere output truncated at {request.max_output_tokens} tokens.",
                                    failure_type=FailureType.OUTPUT_TRUNCATED, provider=PROVIDER)
    if finish not in ("", "COMPLETE", "STOP_SEQUENCE"):
        raise ProviderUnavailableError(f"Cohere stopped with {finish}.", failure_type=FailureType.SERVER_ERROR,
                                       provider=PROVIDER)
    text = "".join(part.get("text", "") for part in reply.get("message", {}).get("content") or []
                   if part.get("type") == "text")
    return make_result(
        PROVIDER, request.operation, raw_text=text, model=body["model"],
        data=parse_json_object(text, provider=PROVIDER) if request.output_schema else None,
        usage=reply.get("usage", {}).get("tokens") or {})
