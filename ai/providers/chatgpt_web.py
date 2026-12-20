"""ChatGPT Web provider (USE_CHATGPT_WEB), second in the order.

Opening the project, attaching, typing and sending are done by this project's own, working
functions in linkedin/services/chatgpt_cvs_generator.py. Only reading the JSON reply is new.
"""

from __future__ import annotations

from typing import Any

from ai.errors import FailureType, ProviderUnavailableError
from ai.json_utils import parse_json_object
from ai.provider_result import AIRequest, make_result
from ai.providers.web_common import (
    chat_message, close_own_tab, ensure_chrome, keep_page_active, map_browser_error, wait_for_json_reply,
    write_request_file,
)
from ai.settings import OP_CV_GENERATE, env_value

PROVIDER = "chatgpt_web"
# Page layout since December 2026, then the older one.
ASSISTANT = "[data-chatgpt-assistant-response], div[data-message-author-role='assistant']"
STOP = ("button[data-testid='stop-button'], button[aria-label='Stop streaming'], "
        "button[aria-label='Stop generating']")


def project_url(request: AIRequest) -> str:
    """CV generation uses the role's project; grouping and matching use the grouping project."""
    from linkedin.services.chatgpt_cvs_generator import ROLE_PROJECT_URLS
    from linkedin.services.chatgpt_job_grouping import CHATGPT_GROUPING_PROJECT_URL

    if request.operation == OP_CV_GENERATE:
        return ROLE_PROJECT_URLS[request.log_context["role"]]
    return env_value("CHATGPT_JSON_PROJECT_URL") or CHATGPT_GROUPING_PROJECT_URL


def call_chatgpt_web(request: AIRequest, settings: dict[str, Any]) -> dict[str, Any]:
    ensure_chrome(PROVIDER)
    from selenium.webdriver.common.by import By

    from linkedin.services import chatgpt_cvs_generator as chatgpt

    url = project_url(request)
    request_file = write_request_file(request)
    message = chat_message(request_file)
    driver = None
    try:
        driver = chatgpt.attach_to_existing_chrome()
        earlier_tabs = driver.window_handles
        draft = chatgpt.open_fresh_chat_tab(driver, url)
        keep_page_active(driver)
        chatgpt.backup_existing_draft(request_file.with_name("chatgpt_replaced_drafts.json"),
                                      role=request.operation, project_url=url, draft=draft)
        chatgpt.clear_project_landing_draft(driver)
        chatgpt.attach_file(driver, request_file)
        chatgpt.fill_prompt(driver, message)
        chatgpt.submit_prompt(driver, url, message, request_file.name)
        text = wait_for_json_reply(
            driver, PROVIDER, baseline=0, markers=settings["markers"],
            timeout=float(settings["response_timeout_seconds"]),
            messages=lambda: driver.find_elements(By.CSS_SELECTOR, ASSISTANT),
            busy=lambda: bool(driver.find_elements(By.CSS_SELECTOR, STOP)),
            page_text=lambda: driver.execute_script("return document.body.innerText") or "")
        chat_url = driver.current_url
        close_own_tab(driver, earlier_tabs)
    except chatgpt.SubmissionUnconfirmed as exc:
        raise ProviderUnavailableError(str(exc), failure_type=FailureType.BROWSER_UI_TIMEOUT, provider=PROVIDER,
                                       retryable=False) from exc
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
