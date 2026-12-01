
"""CLI entry point:
python -m src.main <command> <site_name>
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from urllib.parse import urlparse

from src import config
from src.browser.session import (
    SessionNotFoundError,
    load_session,
    save_session,
)

logger = logging.getLogger("job_automator")


def cmd_login(site_name: str) -> int:
    """Manually log in and save the browser session."""
    site = config.get_site(site_name)
    save_session(site.name, site.login_url)
    return 0


def cmd_check_session(site_name: str) -> int:
    """Check whether the saved session is valid."""

    from playwright.sync_api import sync_playwright
    from src.browser.stealth import apply_stealth

    site = config.get_site(site_name)
    state_file = load_session(site.name)

    settings = config.load_settings()
    browser_cfg = settings.get("browser", {})

    texts = settings.get("login_button_texts") or ["Login", "Sign in"]

    pattern = re.compile(
        r"^\s*(" + "|".join(re.escape(t) for t in texts) + r")\s*$",
        re.IGNORECASE,
    )

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=browser_cfg.get("headless_check", False),
            slow_mo=browser_cfg.get("slow_mo_ms", 0),
        )

        try:
            context = browser.new_context(
                storage_state=str(state_file),
                viewport=browser_cfg.get("viewport")
                or {"width": 1366, "height": 800},
                locale=browser_cfg.get("locale", "en-IN"),
                timezone_id=browser_cfg.get(
                    "timezone_id", "Asia/Kolkata"
                ),
            )

            page = context.new_page()
            apply_stealth(page)

            page.set_default_navigation_timeout(
                browser_cfg.get("navigation_timeout_ms", 45000)
            )

            logger.info("Opening %s with saved session", site.base_url)

            page.goto(site.base_url)
            page.wait_for_load_state("domcontentloaded")

            title = page.title()
            final_url = page.url

            login_path = urlparse(site.login_url).path.rstrip("/")

            redirected = (
                bool(login_path)
                and urlparse(final_url).path.startswith(login_path)
            )

            candidates = page.locator("a, button").filter(
                has_text=pattern
            )

            login_button_visible = any(
                candidates.nth(i).is_visible()
                for i in range(candidates.count())
            )

        finally:
            browser.close()

    print(f"Site:                  {site.name}")
    print(f"Page title:            {title}")
    print(f"Final URL:             {final_url}")
    print(f"Redirected to login:   {'YES' if redirected else 'no'}")
    print(
        f"Login button present:  "
        f"{'YES' if login_button_visible else 'no'}"
    )

    if redirected or login_button_visible:
        print("\nSession looks INVALID or expired.")
        return 1

    print("\nSession looks valid.")
    return 0


def ensure_session(site_name: str) -> bool:
    """
    Ensure a valid session exists before job automation.

    If no session exists or the saved session has expired,
    open the browser for manual OTP authentication.
    """

    site = config.get_site(site_name)

    print("\nChecking saved session...")

    # Check whether a saved session exists.
    try:
        load_session(site.name)

    except SessionNotFoundError:
        print("\nNo saved session found.")
        print("Opening browser for login...")

        save_session(site.name, site.login_url)

    # Validate the saved session.
    if cmd_check_session(site_name) == 0:
        print("\nSession is valid.")
        print("Ready to start job automation.")

        return True

    # Session expired or invalid.
    print("\nYour session has expired or is invalid.")
    print("Please complete OTP authentication in the browser.")

    save_session(site.name, site.login_url)

    # Verify the refreshed session.
    print("\nVerifying refreshed session...")

    if cmd_check_session(site_name) == 0:
        print("\nSession refreshed successfully!")
        print("Ready to start job automation.")

        return True

    print("\nSession verification failed.")
    print("Job automation cannot continue.")

    return False


def cmd_ensure_session(site_name: str) -> int:
    """CLI command for automatic session validation."""

    if ensure_session(site_name):
        return 0

    return 1


def build_parser() -> argparse.ArgumentParser:

    try:
        site_names = sorted(config.load_sites())
    except config.ConfigError:
        site_names = []

    parser = argparse.ArgumentParser(
        prog="python -m src.main",
        description="job-automator: browser session tools",
    )

    sub = parser.add_subparsers(
        dest="command",
        required=True,
    )

    commands = (
        ("login", "Log in manually and save the session"),
        ("check-session", "Verify a saved session"),
        ("ensure-session", "Automatically validate or refresh a session"),
    )

    for name, helptext in commands:
        p = sub.add_parser(name, help=helptext)
        p.add_argument(
            "site_name",
            choices=site_names or None,
            metavar="site_name",
        )

    return parser


def main(argv: list[str] | None = None) -> int:

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        stream=sys.stdout,
    )

    args = build_parser().parse_args(argv)

    try:
        if args.command == "login":
            return cmd_login(args.site_name)

        elif args.command == "check-session":
            return cmd_check_session(args.site_name)

        elif args.command == "ensure-session":
            return cmd_ensure_session(args.site_name)

    except (SessionNotFoundError, config.ConfigError) as exc:
        logger.error("%s", exc)
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
