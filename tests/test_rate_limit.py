from types import SimpleNamespace

from utils.rate_limit import allow_action


def test_sliding_window_blocks_and_then_allows(monkeypatch):
    clock = {"now": 100.0}
    monkeypatch.setattr("utils.rate_limit.time.monotonic", lambda: clock["now"])
    context = SimpleNamespace(application=SimpleNamespace(bot_data={}))

    assert allow_action(context, -100, 7, "test", limit=2, window_seconds=5)
    assert allow_action(context, -100, 7, "test", limit=2, window_seconds=5)
    assert not allow_action(context, -100, 7, "test", limit=2, window_seconds=5)

    clock["now"] = 106.0
    assert allow_action(context, -100, 7, "test", limit=2, window_seconds=5)


def test_rate_limits_are_isolated_by_chat_and_action():
    context = SimpleNamespace(application=SimpleNamespace(bot_data={}))
    assert allow_action(context, -100, 7, "warn", limit=1)
    assert not allow_action(context, -100, 7, "warn", limit=1)
    assert allow_action(context, -200, 7, "warn", limit=1)
    assert allow_action(context, -100, 7, "ban", limit=1)
