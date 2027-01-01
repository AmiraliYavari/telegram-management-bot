import logging

from core.logging import SecretRedactionFilter


def test_redacts_token_from_log_message():
    record = logging.LogRecord(
        "test", logging.INFO, __file__, 1,
        "request failed token=%s", ("123456:abcdefghijklmnopqrstuvwxyzABCDE",), None
    )
    SecretRedactionFilter().filter(record)
    assert "abcdefghijklmnopqrstuvwxyz" not in record.getMessage()
    assert "[REDACTED]" in record.getMessage()
