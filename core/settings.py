"""Validated application settings. Importing this module never starts services."""
from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


class ConfigurationError(ValueError):
    """Raised when required configuration is missing or invalid."""


def _int(name: str, default: int, minimum: int = 1, maximum: int = 86400) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise ConfigurationError(f"{name} must be between {minimum} and {maximum}")
    return value


def _float(name: str, default: float, minimum: float = 0.1, maximum: float = 300.0) -> float:
    raw = os.getenv(name, str(default))
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(f"{name} must be a number") from exc
    if not minimum <= value <= maximum:
        raise ConfigurationError(f"{name} must be between {minimum} and {maximum}")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    proxy_url: str
    db_path: str
    warn_limit: int
    spam_threshold: int
    spam_window_sec: int
    xp_per_message: int
    xp_cooldown_sec: int
    api_connect_timeout_sec: float
    api_read_timeout_sec: float
    api_write_timeout_sec: float
    api_pool_timeout_sec: float
    admin_cache_ttl_sec: int
    log_level: str

    @classmethod
    def from_env(cls, *, require_token: bool = True) -> "Settings":
        token = os.getenv("BOT_TOKEN", "").strip()
        if require_token and not token:
            raise ConfigurationError("BOT_TOKEN is required. Set it in .env or the environment.")
        if token and (":" not in token or len(token) < 20):
            raise ConfigurationError("BOT_TOKEN does not look like a valid Telegram bot token.")

        proxy = os.getenv("PROXY_URL", "").strip()
        if proxy:
            parsed = urlparse(proxy)
            if parsed.scheme not in {"http", "https", "socks5", "socks5h"} or not parsed.hostname:
                raise ConfigurationError("PROXY_URL must be a valid http(s) or socks5 URL.")

        level = os.getenv("LOG_LEVEL", "INFO").upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError("LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL.")

        return cls(
            bot_token=token, proxy_url=proxy,
            db_path=os.getenv("DB_PATH", "data/bot.db").strip() or "data/bot.db",
            warn_limit=_int("WARN_LIMIT", 3, 1, 100),
            spam_threshold=_int("SPAM_THRESHOLD", 5, 2, 1000),
            spam_window_sec=_int("SPAM_WINDOW_SEC", 10, 1, 3600),
            xp_per_message=_int("XP_PER_MESSAGE", 10, 1, 10000),
            xp_cooldown_sec=_int("XP_COOLDOWN_SEC", 60, 0, 86400),
            api_connect_timeout_sec=_float("API_CONNECT_TIMEOUT_SEC", 20),
            api_read_timeout_sec=_float("API_READ_TIMEOUT_SEC", 30),
            api_write_timeout_sec=_float("API_WRITE_TIMEOUT_SEC", 20),
            api_pool_timeout_sec=_float("API_POOL_TIMEOUT_SEC", 10),
            admin_cache_ttl_sec=_int("ADMIN_CACHE_TTL_SEC", 60, 1, 3600),
            log_level=level,
        )


def load_settings(*, require_token: bool = True) -> Settings:
    return Settings.from_env(require_token=require_token)
