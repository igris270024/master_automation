
"""Login session persistence via Playwright storage_state."""

from __future__ import annotations

import logging
from pathlib import Path

from src import config

logger = logging.getLogger(__name__)


class SessionNotFoundError(FileNotFoundError):
    """Raised when no saved session exists for a site."""


def state_path(site_name: str) -> Path:
    return config.STATE_DIR / f"{site_name}_state.json"


def load_session(site_name: str) -> Path:
    path = state_path(site_name)
    if not path.is_file():
        raise SessionNotFoundError(
            f"No saved session for '{site_name}'. "
            f"Run: python -m src.main login {site_name}"
        )
    return path


def save_session(site_name: str, login_url: str) -> Path:
    """Reuse an existing valid session or authenticate and save a new one."""

    from playwright.sync_api import sync_playwright
    from src.browser.stealth import apply_stealth

    settings = config.load_settings().get("browser", {})
    viewport = settings.get("viewport") or {"width": 1366, "height": 800}

    out_path = state_path(site_name)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=False,
            slow_mo=settings.get("slow_mo_ms", 0),
        )

        try:
            context_args = {
                "viewport": viewport,
                "locale": settings.get("locale", "en-IN"),
                "timezone_id": settings.get("timezone_id", "Asia/Kolkata"),
            }

            # Reuse saved cookies and local storage if available.
            if out_path.is_file():
                context_args["storage_state"] = str(out_path)
                logger.info("Loading existing session for %s", site_name)

            context = browser.new_context(**context_args)

            page = context.new_page()
            apply_stealth(page)

            page.set_default_navigation_timeout(
                settings.get("navigation_timeout_ms", 45000)
            )

            logger.info("Opening %s", login_url)
            page.goto(login_url)
            page.wait_for_load_state("domcontentloaded")

            input(
                "\nIf already logged in, press Enter to save the session. "
                "Otherwise complete OTP/login first, then press Enter: "
            )

            context.storage_state(path=str(out_path))
            logger.info("Session saved to %s", out_path)

        finally:
            browser.close()

    return out_path
