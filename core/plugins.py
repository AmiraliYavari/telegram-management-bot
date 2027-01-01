"""Explicit, allowlisted plugin registry. No dynamic imports or eval."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Any


@dataclass(frozen=True, slots=True)
class Plugin:
    name: str
    version: str
    permissions: frozenset[str]
    setup: Callable[[Any], None] | None = None
    shutdown: Callable[[], None] | None = None


class PluginRegistry:
    def __init__(self, allowed: set[str] | None = None) -> None:
        self._allowed = set(allowed or ())
        self._plugins: dict[str, Plugin] = {}

    def register(self, plugin: Plugin) -> None:
        if not plugin.name or len(plugin.name) > 64:
            raise ValueError("Plugin name must contain 1-64 characters.")
        if plugin.name not in self._allowed:
            raise PermissionError("Plugin is not in the allowlist.")
        if plugin.name in self._plugins:
            raise ValueError("Plugin is already registered.")
        if any(not permission or len(permission) > 80 for permission in plugin.permissions):
            raise ValueError("Invalid plugin permission declaration.")
        self._plugins[plugin.name] = plugin

    def get(self, name: str) -> Plugin | None:
        return self._plugins.get(name)

    def list(self) -> tuple[Plugin, ...]:
        return tuple(self._plugins[name] for name in sorted(self._plugins))

    def start(self, application: Any) -> None:
        started: list[Plugin] = []
        try:
            for plugin in self.list():
                if plugin.setup:
                    plugin.setup(application)
                started.append(plugin)
        except Exception:
            for plugin in reversed(started):
                if plugin.shutdown:
                    plugin.shutdown()
            raise

    def stop(self) -> None:
        for plugin in reversed(self.list()):
            if plugin.shutdown:
                plugin.shutdown()
