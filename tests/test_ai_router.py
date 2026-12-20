import pytest

from ai.errors import (
    AIConfigurationError, AllProvidersUnavailableError, ApplicationError, InputValidationError,
    OutputValidationError, ProviderUnavailableError,
)
from ai.json_utils import parse_json_object
from ai.provider_result import AIRequest, make_result
from ai.provider_router import execute_ai_task
from ai.settings import PROVIDER_PRIORITY, load_ai_config

SCHEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"],
          "additionalProperties": False}


def run(behaviour, off=(), validator=None):
    """behaviour: {provider: [answer or exception per call]}; providers not listed are down."""
    calls = []

    def make(name):
        def call(request, _settings):
            calls.append((name, request.user_prompt))
            script = behaviour.get(name)
            item = script.pop(0) if script else ProviderUnavailableError("down", retryable=False)
            if isinstance(item, Exception):
                raise item
            return make_result(name, request.operation, data=item)
        return call

    config = load_ai_config()
    config["flags"] = {name: name not in off for name in PROVIDER_PRIORITY}
    request = AIRequest("group_jobs", "system", "user", output_schema=SCHEMA)
    try:
        return execute_ai_task(request, config=config, validator=validator, sleep=lambda _s: None,
                               functions={name: make(name) for name in PROVIDER_PRIORITY}), calls
    except Exception as exc:
        exc.calls = calls
        raise


def test_order_is_claude_web_first_cohere_last():
    with pytest.raises(AllProvidersUnavailableError) as error:
        run({})
    assert [name for name, _ in error.value.calls] == [
        "claude_web", "chatgpt_web", "claude_api", "chatgpt_api", "cohere_api"]


def test_first_success_stops():
    result, calls = run({"claude_web": [{"x": 1}]})
    assert result["provider"] == "claude_web" and len(calls) == 1


def test_disabled_provider_is_never_called():
    result, calls = run({"chatgpt_web": [{"x": 1}]}, off=("claude_web",))
    assert result["provider"] == "chatgpt_web" and len(calls) == 1


def test_all_disabled():
    with pytest.raises(AIConfigurationError):
        run({}, off=PROVIDER_PRIORITY)


def test_bad_web_answer_moves_to_next_provider():
    result, _ = run({"claude_web": [{"wrong": 1}], "chatgpt_web": [{"x": 2}]})
    assert result["provider"] == "chatgpt_web"


def test_api_gets_one_correction_with_feedback():
    result, calls = run({"cohere_api": [{"x": "no"}, {"x": 3}]})
    assert result["provider"] == "cohere_api"
    assert "PREVIOUS ANSWER WAS REJECTED" in calls[-1][1]


def test_rate_limit_is_retried_on_the_same_api():
    limit = ProviderUnavailableError("429")
    result, calls = run({"claude_api": [limit, limit, {"x": 4}]})
    assert result["provider"] == "claude_api" and len(calls) == 5


def test_failed_business_check_falls_back():
    def check(data):
        if data["x"] < 5:
            raise OutputValidationError("too small", details={"problems": ["x must be 5"]})
        return data

    result, _ = run({"claude_web": [{"x": 1}], "chatgpt_web": [{"x": 5}]}, validator=check)
    assert result["provider"] == "chatgpt_web"


@pytest.mark.parametrize("error, expected", [(InputValidationError("no JD"), InputValidationError),
                                             (KeyError("bug"), ApplicationError)])
def test_our_own_defects_stop_without_fallback(error, expected):
    with pytest.raises(expected) as raised:
        run({"claude_web": [error], "chatgpt_web": [{"x": 1}]})
    assert len(raised.value.calls) == 1


@pytest.mark.parametrize("text", ['{"a": 1}', 'Sure:\n```json\n{"a": 1}\n```\nDone', 'json\nCopy\n{"a": 1}'])
def test_json_is_found_in_chat_text(text):
    assert parse_json_object(text) == {"a": 1}


def test_raw_newline_inside_string_is_accepted():
    assert parse_json_object('{"a": "line1\nline2"}')["a"] == "line1\nline2"
