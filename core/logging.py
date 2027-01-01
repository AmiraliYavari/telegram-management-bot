"""Safe logging defaults with best-effort secret redaction."""
from __future__ import annotations

import logging
import re

_SECRET_PATTERNS = (
    re.compile(r"(?i)(bot_token|token|password|secret|authorization)(\s*[=:]\s*)([^\s,;]+)"),
    re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{20,}\b"),
)


class SecretRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
            message = _SECRET_PATTERNS[0].sub(r"\1\2[REDACTED]", message)
            message = _SECRET_PATTERNS[1].sub("[REDACTED_TELEGRAM_TOKEN]", message)
            record.msg = message
            record.args = ()
        except Exception:
            record.msg = "[LOG_MESSAGE_REDACTED]"
            record.args = ()
        return True


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.addFilter(SecretRedactionFilter())
    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    ))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
