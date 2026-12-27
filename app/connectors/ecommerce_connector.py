"""Authorized E-Commerce Playwright Connector.

Safety guardrails:
- Interacts strictly with URLs allowlisted in ECOMMERCE_APPROVED_URLS.
- Uses resilient generic selectors with fallbacks (no site-specific bypass scripts).
- Stops immediately on CAPTCHA or login walls and reports the limitation honestly.
"""

from __future__ import annotations

from typing import Any

from app.config import settings
from app.connectors.base import (
    BaseConnector,
    ConnectorStatus,
    NormalizedIncomingMessage,
    SendResult,
    utcnow_iso,
)
from app.security import is_approved_ecommerce_url

CHAT_INPUT_SELECTORS = [
    "textarea[data-chat-input]",
    "input[data-chat-input]",
    "textarea[placeholder*='message' i]",
    "input[placeholder*='message' i]",
    "textarea[placeholder*='ask' i]",
    "textarea[name*='message' i]",
    "form textarea",
    "input[type='text']",
]

CHAT_SUBMIT_SELECTORS = [
    "button[data-chat-send]",
    "button[type='submit']",
    "button:has-text('Send')",
    "button:has-text('Submit')",
    "input[type='submit']",
]

REPLY_CONTAINER_SELECTORS = [
    "[data-chat-reply]",
    ".chat-message.incoming",
    ".bot-reply",
    ".support-reply",
    "[role='log'] .reply",
    ".messages .seller",
]

CAPTCHA_INDICATORS = [
    "captcha",
    "recaptcha",
    "hcaptcha",
    "verify you are human",
    "cloudflare turnstile",
    "are you a robot",
]

LOGIN_WALL_SELECTORS = [
    "input[type='password']",
    "form[action*='login' i]",
    "form[action*='signin' i]",
]


class EcommerceConnector(BaseConnector):
    platform = "ecommerce"

    def __init__(self) -> None:
        self._last_checked: str | None = None
        self._playwright_available: bool | None = None
        self._last_error: str | None = None

    def _check_playwright_import(self) -> bool:
        try:
            import playwright.sync_api  # noqa: F401

            self._playwright_available = True
            return True
        except Exception as exc:
            self._playwright_available = False
            self._last_error = f"Playwright unavailable: {exc}"
            return False

    def connect(self) -> ConnectorStatus:
        self._last_checked = utcnow_iso()
        if not settings.ecommerce_approved_urls:
            return self.get_status()
        self._check_playwright_import()
        return self.get_status()

    def receive_message(self, payload: dict[str, Any]) -> NormalizedIncomingMessage | None:
        url = str(payload.get("page_url", "")).strip()
        text = str(payload.get("content", "")).strip()
        if not url or not text:
            return None
        return NormalizedIncomingMessage(
            platform=self.platform,
            account_identifier=url,
            message_id=str(payload.get("message_id", f"ecom-{utcnow_iso()}")),
            content=text,
            timestamp=str(payload.get("timestamp", utcnow_iso())),
            raw_metadata={"page_url": url, "source": payload.get("source", "playwright")},
        )

    def send_message(
        self,
        recipient: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> SendResult:
        """Open an authorized e-commerce URL via Playwright, detect chat/form, send message, read reply."""
        page_url = (metadata or {}).get("website_url") or recipient
        if not is_approved_ecommerce_url(page_url):
            return SendResult(
                ok=False,
                delivery_status="blocked",
                error=(
                    f"URL '{page_url}' is not in ECOMMERCE_APPROVED_URLS. "
                    "AGAZHI AI interacts only with authorized test websites."
                ),
            )

        if not self._check_playwright_import():
            return SendResult(
                ok=False,
                delivery_status="failed",
                error="Playwright is not installed in this environment. Install with `pip install playwright && playwright install chromium`.",
            )

        from playwright.sync_api import sync_playwright

        recorded_at = utcnow_iso()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=settings.playwright_headless)
                try:
                    page = browser.new_page()
                    page.set_default_timeout(settings.playwright_timeout_ms)
                    page.goto(page_url, wait_until="domcontentloaded")

                    # Safety stop 1: CAPTCHA / anti-bot check (never bypass)
                    body_text = (page.inner_text("body") or "").lower()
                    for marker in CAPTCHA_INDICATORS:
                        if marker in body_text:
                            return SendResult(
                                ok=False,
                                delivery_status="blocked",
                                error=f"Stopped on CAPTCHA/bot challenge ('{marker}') at {page.url}. No bypass attempted.",
                                raw_response={"page_url": page.url, "timestamp": recorded_at, "limitation": "captcha_detected"},
                            )

                    # Safety stop 2: Login wall check (never bypass)
                    for sel in LOGIN_WALL_SELECTORS:
                        if page.locator(sel).count() > 0:
                            return SendResult(
                                ok=False,
                                delivery_status="blocked",
                                error=f"Stopped on login wall ('{sel}') at {page.url}. Authentication is never bypassed.",
                                raw_response={"page_url": page.url, "timestamp": recorded_at, "limitation": "login_required"},
                            )

                    # Resilient chat input detection
                    input_locator = None
                    used_input_selector = None
                    for sel in CHAT_INPUT_SELECTORS:
                        loc = page.locator(sel).first
                        if loc.count() > 0 and loc.is_visible():
                            input_locator = loc
                            used_input_selector = sel
                            break

                    if input_locator is None:
                        return SendResult(
                            ok=False,
                            delivery_status="failed",
                            error=f"No compatible chat widget or inquiry form detected on {page.url}.",
                            raw_response={"page_url": page.url, "timestamp": recorded_at},
                        )

                    # Resilient submit detection
                    submit_locator = None
                    used_submit_selector = None
                    for sel in CHAT_SUBMIT_SELECTORS:
                        loc = page.locator(sel).first
                        if loc.count() > 0 and loc.is_visible():
                            submit_locator = loc
                            used_submit_selector = sel
                            break

                    before_count = 0
                    for sel in REPLY_CONTAINER_SELECTORS:
                        c = page.locator(sel).count()
                        if c > before_count:
                            before_count = c

                    input_locator.fill(content)
                    if submit_locator is not None:
                        submit_locator.click()
                    else:
                        input_locator.press("Enter")

                    page.wait_for_timeout(800)

                    # Collect any visible reply text
                    reply_text = ""
                    used_reply_selector = None
                    for sel in REPLY_CONTAINER_SELECTORS:
                        locs = page.locator(sel)
                        cnt = locs.count()
                        if cnt > 0:
                            reply_text = (locs.nth(cnt - 1).inner_text() or "").strip()
                            used_reply_selector = sel
                            break

                    return SendResult(
                        ok=True,
                        delivery_status="sent",
                        message_id=f"ecom-{int(datetime_now_ms())}",
                        raw_response={
                            "page_url": page.url,
                            "timestamp": recorded_at,
                            "input_selector": used_input_selector,
                            "submit_selector": used_submit_selector,
                            "reply_selector": used_reply_selector,
                            "reply_text": reply_text,
                        },
                    )
                finally:
                    browser.close()
        except Exception as exc:
            err = f"Playwright interaction error on {page_url}: {type(exc).__name__}: {exc}"
            self._last_error = err
            return SendResult(
                ok=False,
                delivery_status="failed",
                error=err,
                raw_response={"page_url": page_url, "timestamp": recorded_at},
            )

    def get_status(self) -> ConnectorStatus:
        approved_count = len(settings.ecommerce_approved_urls)
        if approved_count == 0:
            return ConnectorStatus(
                platform=self.platform,
                status="PENDING_APPROVAL",
                live_verified=False,
                mode="playwright_unconfigured",
                reason="No authorized URLs configured in ECOMMERCE_APPROVED_URLS.",
                required_credentials=["ECOMMERCE_APPROVED_URLS"],
                missing_credentials=["ECOMMERCE_APPROVED_URLS"],
                last_checked=self._last_checked,
            )

        if self._playwright_available is False:
            return ConnectorStatus(
                platform=self.platform,
                status="ERROR",
                live_verified=False,
                mode="playwright",
                reason=self._last_error or "Playwright library not installed.",
                required_credentials=["ECOMMERCE_APPROVED_URLS"],
                missing_credentials=[],
                last_checked=self._last_checked,
                details={"approved_urls": settings.ecommerce_approved_urls},
            )

        return ConnectorStatus(
            platform=self.platform,
            status="RESTRICTED",
            live_verified=bool(self._playwright_available),
            mode="playwright_authorized_only",
            reason=(
                f"Restricted strictly to {approved_count} authorized test website(s). "
                "Stops on CAPTCHA/login walls without bypass."
            ),
            required_credentials=["ECOMMERCE_APPROVED_URLS"],
            missing_credentials=[],
            last_checked=self._last_checked,
            details={"approved_urls": settings.ecommerce_approved_urls},
        )


def datetime_now_ms() -> float:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).timestamp() * 1000
