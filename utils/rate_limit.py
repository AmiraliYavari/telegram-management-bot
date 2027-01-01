"""Process-local sliding-window limits for user-triggered bot actions."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Any


def allow_action(
    context: Any,
    chat_id: int,
    user_id: int,
    action: str,
    *,
    limit: int = 5,
    window_seconds: float = 10.0,
) -> bool:
    """Return False when this user exceeded the action quota in this process."""
    if limit < 1 or window_seconds <= 0:
        raise ValueError("Rate-limit parameters must be positive.")

    store = context.application.bot_data.setdefault("_action_rate_limits", {})
    now = time.monotonic()
    key = (chat_id, user_id, action)
    events = store.setdefault(key, deque())
    cutoff = now - window_seconds

    while events and events[0] <= cutoff:
        events.popleft()

    if len(events) >= limit:
        return False

    events.append(now)

    # Bound memory in long-running, high-churn bots.
    if len(store) > 10000:
        stale_before = now - max(window_seconds, 60.0)
        for stored_key, timestamps in list(store.items()):
            while timestamps and timestamps[0] <= stale_before:
                timestamps.popleft()
            if not timestamps:
                store.pop(stored_key, None)

    return True
