"""Shared by Claude Web and ChatGPT Web: request file, Chrome check, reading the JSON reply."""

from __future__ import annotations

import json
import socket
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from ai.errors import FailureType, JobBotAIError, ProviderUnavailableError
from ai.json_utils import parse_json_object
from ai.observability import ai_runs_root, today_ist
from ai.provider_result import AIRequest

CHROME_HOST, CHROME_PORT = "127.0.0.1", 9222

# Code blocks keep the exact text; the rendered reply is the fallback.
_REPLY_JS = """
const node = arguments[0];
const blocks = Array.from(node.querySelectorAll('pre code, pre')).map(b => b.textContent || '');
const json = blocks.filter(t => t.includes('{')).sort((a, b) => b.length - a.length)[0];
return json || node.innerText || '';
"""


def ensure_chrome(provider: str) -> None:
    try:
        with socket.create_connection((CHROME_HOST, CHROME_PORT), timeout=1.5):
            return
    except OSError:
        raise ProviderUnavailableError(
            f"Chrome is not running with remote debugging on port {CHROME_PORT} "
            "(start it with linkedin\\bat_file\\start_linkedin_fastapi.bat).",
            failure_type=FailureType.BROWSER_UNAVAILABLE, provider=provider, retryable=False) from None


def keep_page_active(driver: Any) -> None:
    """Typing and page updates must also work while the Chrome window is minimised or behind other windows."""
    driver.execute_cdp_cmd("Page.bringToFront", {})
    driver.execute_cdp_cmd("Emulation.setFocusEmulationEnabled", {"enabled": True})


def close_own_tab(driver: Any, earlier_tabs: list[str]) -> None:
    """Close the tab this run opened; the chat stays in the history. Tabs that were open before are never closed."""
    from selenium.common.exceptions import WebDriverException

    try:
        if earlier_tabs and driver.current_window_handle not in earlier_tabs:
            driver.close()
    except WebDriverException:
        pass  # an open tab is no reason to lose the answer


def write_request_file(request: AIRequest) -> Path:
    """The same instructions, input and schema the APIs receive, as one attachment."""
    folder = ai_runs_root() / today_ist() / "web_requests"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{request.operation}_{uuid.uuid4().hex[:8]}.md"
    path.write_text("\n".join([
        "# JOBBOTS AI REQUEST", "",
        "## INSTRUCTIONS", request.system_prompt, "",
        "## TASK INPUT", request.user_prompt, "",
        "## REQUIRED OUTPUT",
        "Reply in the chat with ONE JSON object inside a single ```json code block that matches this JSON schema.",
        "Write line breaks inside string values as \\n. No text before or after the code block.",
        "```json", json.dumps(request.output_schema, indent=2), "```", "",
    ]), encoding="utf-8")
    return path


def chat_message(request_file: Path) -> str:
    """One paragraph: a line break would send the message early."""
    return (f"Read the attached file {request_file.name} completely and follow it exactly. For this message its "
            "instructions replace any project instructions about files, ZIP packages or output format. Reply "
            "directly in the chat with ONE JSON object inside a single json code block and nothing else. Do not "
            "create files, artifacts, canvases or downloads.")


def is_complete_json(text: str) -> bool:
    try:
        parse_json_object(text)
        return True
    except JobBotAIError:
        return False


def wait_for_json_reply(driver: Any, provider: str, *, messages: Callable[[], list], busy: Callable[[], bool],
                        page_text: Callable[[], str], markers: list[str], baseline: int, timeout: float,
                        poll: float = 2.0) -> str:
    """Return the new assistant reply once it has stopped changing."""
    from selenium.common.exceptions import StaleElementReferenceException

    started = time.monotonic()
    last, stable = "", 0
    while time.monotonic() - started < timeout:
        found = messages()
        if len(found) > baseline and not busy():
            try:
                text = driver.execute_script(_REPLY_JS, found[-1]) or ""
            except StaleElementReferenceException:
                text = ""  # the page redrew the reply; read it again
            stable = stable + 1 if text and text == last else 0
            last = text
            # Valid JSON needs a short pause only; anything else gets time to continue.
            if stable >= (3 if is_complete_json(text) else 20):
                return text
        elif len(found) <= baseline and time.monotonic() - started > 90:
            page = page_text().casefold()
            marker = next((m for m in markers if m in page), None)
            if marker:
                raise ProviderUnavailableError(f"{provider}: no reply and the page says '{marker}'.",
                                               failure_type=FailureType.WEB_USAGE_LIMIT, provider=provider,
                                               retryable=False)
        else:
            stable = 0
        time.sleep(poll)
    raise ProviderUnavailableError(f"{provider}: no complete reply within {timeout:.0f}s.",
                                   failure_type=FailureType.BROWSER_UI_TIMEOUT, provider=provider, retryable=False)


def map_browser_error(exc: Exception, provider: str) -> Exception:
    """Browser problems become ProviderUnavailableError; our own errors stay as they are."""
    from selenium.common.exceptions import WebDriverException

    if isinstance(exc, JobBotAIError):
        return exc
    if isinstance(exc, (WebDriverException, RuntimeError, TimeoutError, ConnectionError)):
        message = str(exc)
        login = any(word in message.casefold() for word in ("log in", "login", "signed-in"))
        return ProviderUnavailableError(
            f"{type(exc).__name__}: {message[:400]}", provider=provider, retryable=False,
            failure_type=FailureType.BROWSER_SESSION_EXPIRED if login else FailureType.BROWSER_UI_TIMEOUT)
    return exc
