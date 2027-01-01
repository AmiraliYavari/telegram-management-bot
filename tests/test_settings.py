import pytest

from core.settings import ConfigurationError, Settings


def test_settings_load_with_test_token(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123456:abcdefghijklmnopqrstuvwxyzABCDE")
    settings = Settings.from_env()
    assert settings.bot_token.startswith("123456:")
    assert settings.warn_limit == 3


def test_missing_token_is_rejected(monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    with pytest.raises(ConfigurationError):
        Settings.from_env()


def test_invalid_proxy_is_rejected(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123456:abcdefghijklmnopqrstuvwxyzABCDE")
    monkeypatch.setenv("PROXY_URL", "file:///etc/passwd")
    with pytest.raises(ConfigurationError):
        Settings.from_env()


def test_numeric_bounds_are_enforced(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123456:abcdefghijklmnopqrstuvwxyzABCDE")
    monkeypatch.setenv("WARN_LIMIT", "0")
    with pytest.raises(ConfigurationError):
        Settings.from_env()
