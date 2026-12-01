# job-automator

A personal job-search automation tool built with Python and Playwright.

**Current sprint scope:** browser control layer and login-session persistence only. You log in manually once per site; the session (cookies/local storage) is saved locally and reused later. There are no scrapers, no form filling and no AI features yet.

Supported sites (configured in `config/sites.yaml`): `naukri`, `foundit`, `hirist`, `indeed`, `accio`.

## Prerequisites

- Python 3.9 or newer (3.11+ recommended)
- Chromium for Playwright (installed in step 3 below)
- A desktop environment, since login opens a real, visible browser window

## Install

```bash
# 1. Create and activate a virtual environment
python -m venv .venv

# macOS / Linux
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download the Chromium browser used by Playwright
playwright install chromium
```

Run all commands below from the project root (the folder containing `src/`).

## Usage

### 1. Log in and save a session

```bash
python -m src.main login naukri
```

A Chromium window opens on the site's login page. Log in manually, including any CAPTCHA or OTP. When you are fully logged in, return to the terminal and press **Enter**. The session is saved to `state/naukri_state.json`.

### 2. Check that the session is still valid

```bash
python -m src.main check-session naukri
```

This reopens the site's homepage with the saved session and prints the page title, the final URL, whether you were redirected to the login page, and whether a login button is visible. The exit code is `0` if the session looks valid and `1` if it looks expired.

### Running the tests

```bash
python -m pytest
```

## When the session expires

Sites expire sessions after some time, or when you log out elsewhere. If `check-session` reports a redirect to login or a visible login button, or `load_session` says no session exists, simply log in again:

```bash
python -m src.main login <site_name>
```

This overwrites the old `state/<site_name>_state.json`.

## Configuration

- `config/sites.yaml`: `base_url` and `login_url` per site. Verify the URLs in your own browser before first use; the `accio` entry in particular is a placeholder to confirm.
- `config/settings.yaml`: browser options (viewport, locale, timeouts) and the button texts treated as a "login button".

## Safety statement

- **Personal use only.** This tool is meant to help you with your own job search on your own accounts.
- **No auto-submit.** It never submits applications on your behalf. Any future automation will stop short of submitting and leave the final decision to you.
- Logins are always done manually by you; the tool never stores or types your password.
- Files in `state/` contain live session cookies/tokens. They are git-ignored; never commit, share or upload them.
- Respect each site's terms of service and rate limits.
