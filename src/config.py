"""Configuration loading. All paths are pathlib-based and cross-platform."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "config"
STATE_DIR = PROJECT_ROOT / "state"


class ConfigError(Exception):
    """Raised when configuration is missing or invalid."""


@dataclass(frozen=True)
class SiteConfig:
    name: str
    base_url: str
    login_url: str


def _read_yaml(path: Path) -> dict:
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"Config file must contain a mapping at top level: {path}")
    return data


def load_settings(config_dir: Path | None = None) -> dict:
    return _read_yaml((config_dir or CONFIG_DIR) / "settings.yaml")


def load_sites(config_dir: Path | None = None) -> dict[str, SiteConfig]:
    raw = _read_yaml((config_dir or CONFIG_DIR) / "sites.yaml").get("sites") or {}
    sites: dict[str, SiteConfig] = {}
    for name, entry in raw.items():
        try:
            sites[name] = SiteConfig(
                name=name,
                base_url=entry["base_url"],
                login_url=entry["login_url"],
            )
        except (KeyError, TypeError) as exc:
            raise ConfigError(
                f"Site '{name}' in sites.yaml needs both base_url and login_url"
            ) from exc
    return sites


def get_site(site_name: str, config_dir: Path | None = None) -> SiteConfig:
    sites = load_sites(config_dir)
    if site_name not in sites:
        known = ", ".join(sorted(sites)) or "(none configured)"
        raise ConfigError(f"Unknown site '{site_name}'. Configured sites: {known}")
    return sites[site_name]
