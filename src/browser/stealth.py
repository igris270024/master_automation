"""Thin wrapper around playwright-stealth (supports both 1.x and 2.x APIs)."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def apply_stealth(page) -> None:
    """Apply stealth patches to a sync Playwright page (call before navigating)."""
    try:
        # playwright-stealth 2.x
        from playwright_stealth import Stealth

        Stealth().apply_stealth_sync(page)
    except ImportError:
        # playwright-stealth 1.x
        from playwright_stealth import stealth_sync

        stealth_sync(page)
    logger.debug("Stealth applied to page")
