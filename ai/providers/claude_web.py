"""Claude Web provider (USE_CLAUDE_WEB), first in the order.

Opens a new tab in the signed-in debugger Chrome, attaches the request file, sends one
short message and reads the JSON reply. Other tabs are never touched and Chrome is never closed.
Selectors: config/ai_provider_settings.json.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ai.errors import FailureType, ProviderUnavailableError
from ai.json_utils import parse_json_object
from ai.provider_result import AIRequest, make_result
from ai.providers.web_common import (
    CHROME_HOST, CHROME_PORT, chat_message, close_own_tab, ensure_chrome, keep_page_active, map_browser_error,
    wait_for_json_reply, write_request_file,
)
from ai.settings import PROJECT_UNAVAILABLE_MARKERS, claude_web_url

PROVIDER = "claude_web"


def _unavailable(message: str, failure_type: str) -> ProviderUnavailableError:
    return ProviderUnavailableError(message, failure_type=failure_type, provider=PROVIDER, retryable=False)


def attach_driver() -> Any:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    options = Options()
    options.debugger_address = f"{CHROME_HOST}:{CHROME_PORT}"
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(60)
    return driver


def find(driver: Any, selectors: dict[str, list[str]], key: str) -> list[Any]:
    """Visible elements of the first selector that matches (file inputs are always hidden)."""
    from selenium.common.exceptions import WebDriverException
    from selenium.webdriver.common.by import By

    for css in selectors[key]:
        try:
            found = [e for e in driver.find_elements(By.CSS_SELECTOR, css)
                     if key == "file_input" or e.is_displayed()]
        except WebDriverException:
            continue
        if found:
            return found
    return []


def page_text(driver: Any) -> str:
    return driver.execute_script("return document.body ? document.body.innerText : ''") or ""


def check_page(driver: Any, url: str) -> None:
    current = driver.current_url or ""
    parsed = urlparse(current)
    if parsed.hostname != "claude.ai" or any(part in parsed.path for part in ("/login", "/oauth", "/logout")):
        raise _unavailable(f"Claude needs a login in the debugger Chrome (page: {parsed.hostname}{parsed.path}).",
                           FailureType.BROWSER_SESSION_EXPIRED)
    if "/project/" in url:
        text = page_text(driver).casefold()
        if any(marker in text for marker in PROJECT_UNAVAILABLE_MARKERS):
            raise _unavailable(f"Claude cannot open the configured project {url}. Fix its URL in .env.",
                               FailureType.PROJECT_KNOWLEDGE_UNAVAILABLE)


def wait_for(driver: Any, selectors: dict[str, list[str]], key: str, url: str, timeout: float) -> Any:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        check_page(driver, url)
        found = find(driver, selectors, key)
        if found:
            return found[-1]
        time.sleep(0.4)
    raise _unavailable(f"Claude page element '{key}' not found within {timeout:.0f}s.", FailureType.BROWSER_UI_TIMEOUT)


def attach_file(driver: Any, selectors: dict[str, list[str]], url: str, path: Path) -> None:
    from selenium.common.exceptions import StaleElementReferenceException

    for attempt in range(4):
        try:
            wait_for(driver, selectors, "file_input", url, 30).send_keys(str(path.resolve()))
            break
        except StaleElementReferenceException:  # the page was redrawn before the file was taken
            if attempt == 3:
                raise
            time.sleep(1)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        # The chip may shorten the name, so look for its unique stem.
        if path.stem[-8:] in (driver.page_source or ""):
            time.sleep(3)
            return
        time.sleep(0.5)
    raise _unavailable(f"Claude did not show the attachment {path.name}. Nothing was sent.",
                       FailureType.BROWSER_UI_TIMEOUT)


def composer_text(composer: Any) -> str:
    return " ".join((composer.get_attribute("innerText") or "").split())


def type_message(driver: Any, selectors: dict[str, list[str]], url: str, message: str) -> None:
    """Claude redraws its message box while it loads, so typing may need another try."""
    from selenium.common.exceptions import StaleElementReferenceException
    from selenium.webdriver.common.keys import Keys

    for _ in range(4):
        try:
            composer = wait_for(driver, selectors, "composer", url, 20)
            composer.click()
            present = composer_text(composer)
            if present and not message.startswith(present):
                break  # somebody else's draft: leave it alone
            if present:
                composer.send_keys(Keys.CONTROL, "a")
                composer.send_keys(Keys.DELETE)
            composer.send_keys(message)
            if composer_text(composer) == message:
                return
        except StaleElementReferenceException:
            pass
        time.sleep(1)
    raise _unavailable("Claude's message box does not contain the typed text. Nothing was sent.",
                       FailureType.BROWSER_UI_TIMEOUT)


def type_and_send(driver: Any, selectors: dict[str, list[str]], url: str, message: str) -> None:
    from selenium.common.exceptions import StaleElementReferenceException
    from selenium.webdriver.common.keys import Keys

    type_message(driver, selectors, url, message)

    def sent(seconds: float) -> bool:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            # A new chat gets its own /chat/ address and shows our message, even while the box still has the text.
            if ("/chat/" in (driver.current_url or "") or find(driver, selectors, "user_message")
                    or find(driver, selectors, "stop_button")):
                return True
            try:
                boxes = find(driver, selectors, "composer")
                if boxes and composer_text(boxes[-1]) != message:
                    return True
            except StaleElementReferenceException:
                pass  # the page is being redrawn; look again
            time.sleep(0.5)
        return False

    deadline = time.monotonic() + 60  # the button stays disabled while the file uploads
    while time.monotonic() < deadline:
        try:
            buttons = find(driver, selectors, "send_button")
            clicked = bool(buttons) and buttons[-1].is_enabled()
            if clicked:
                buttons[-1].click()
        except StaleElementReferenceException:
            clicked = sent(3)  # redrawn around the click; go on only if it was not sent
        if clicked:
            if sent(30):
                return
            break
        time.sleep(0.5)
    composer = wait_for(driver, selectors, "composer", url, 10)
    if composer_text(composer) == message:  # still an unsent draft, so Enter cannot send it twice
        composer.send_keys(Keys.ENTER)
        if sent(60):
            return
    raise _unavailable("Claude did not accept the message (usage limit or changed page).",
                       FailureType.BROWSER_UI_TIMEOUT)


def call_claude_web(request: AIRequest, settings: dict[str, Any]) -> dict[str, Any]:
    ensure_chrome(PROVIDER)
    selectors = settings["selectors"]
    url = claude_web_url(request.operation)
    request_file = write_request_file(request)
    driver = None
    try:
        driver = attach_driver()
        earlier_tabs = driver.window_handles
        driver.switch_to.new_window("tab")
        keep_page_active(driver)
        driver.get(url)
        wait_for(driver, selectors, "composer", url, 40)
        time.sleep(2)
        baseline = len(find(driver, selectors, "assistant_message"))
        attach_file(driver, selectors, url, request_file)
        type_and_send(driver, selectors, url, chat_message(request_file))
        text = wait_for_json_reply(
            driver, PROVIDER, baseline=baseline, markers=settings["markers"],
            timeout=float(settings["response_timeout_seconds"]),
            messages=lambda: find(driver, selectors, "assistant_message"),
            busy=lambda: bool(find(driver, selectors, "stop_button")),
            page_text=lambda: page_text(driver))
        chat_url = driver.current_url
        close_own_tab(driver, earlier_tabs)
    except Exception as exc:  # noqa: BLE001 - mapped below
        mapped = map_browser_error(exc, PROVIDER)
        if mapped is exc:
            raise
        raise mapped from exc
    finally:
        if driver is not None:
            driver.service.stop()  # disconnect only; Chrome stays open
    return make_result(PROVIDER, request.operation, data=parse_json_object(text, provider=PROVIDER), raw_text=text,
                       handoff={"chat_url": chat_url, "request_file": str(request_file)})
