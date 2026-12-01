"""Tests for session loading and config reading. No real browser is launched."""

from __future__ import annotations

import sys
from unittest import mock

import pytest

from src import config
from src.browser import session


def test_load_session_raises_when_file_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "STATE_DIR", tmp_path)
    with pytest.raises(session.SessionNotFoundError) as exc:
        session.load_session("naukri")
    msg = str(exc.value)
    assert "naukri" in msg
    assert "python -m src.main login naukri" in msg


def test_load_session_returns_path_when_present(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "STATE_DIR", tmp_path)
    (tmp_path / "naukri_state.json").write_text("{}", encoding="utf-8")
    assert session.load_session("naukri") == tmp_path / "naukri_state.json"


def test_sites_config_is_read_correctly():
    sites = config.load_sites()
    assert set(sites) == {"naukri", "foundit", "hirist", "indeed", "accio"}
    for site in sites.values():
        assert site.base_url.startswith("https://")
        assert site.login_url.startswith("https://")
    assert sites["naukri"].base_url == "https://www.naukri.com"


def test_settings_config_is_read_correctly():
    settings = config.load_settings()
    assert "browser" in settings
    assert settings["browser"]["viewport"]["width"] > 0
    assert "Login" in settings["login_button_texts"]


def test_unknown_site_raises_config_error():
    with pytest.raises(config.ConfigError):
        config.get_site("does-not-exist")


def test_save_session_writes_state_with_mocked_browser(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "STATE_DIR", tmp_path)
    fake_playwright_module = mock.MagicMock()
    pw = fake_playwright_module.sync_playwright.return_value.__enter__.return_value
    monkeypatch.setitem(sys.modules, "playwright", mock.MagicMock())
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_playwright_module)
    monkeypatch.setitem(sys.modules, "playwright_stealth", mock.MagicMock())
    monkeypatch.setattr("builtins.input", lambda _prompt="": "")

    out = session.save_session("naukri", "https://example.com/login")

    assert out == tmp_path / "naukri_state.json"
    pw.chromium.launch.assert_called_once()
    assert pw.chromium.launch.call_args.kwargs["headless"] is False
    context = pw.chromium.launch.return_value.new_context.return_value
    context.storage_state.assert_called_once_with(path=str(out))
