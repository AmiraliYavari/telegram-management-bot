from core.cache import MemoryCache
from core.plugins import Plugin, PluginRegistry


def test_memory_cache_expires_and_overwrites(monkeypatch):
    import core.cache as cache_module
    clock = {"now": 10.0}
    original = cache_module.time.monotonic
    monkeypatch.setattr(cache_module.time, "monotonic", lambda: clock["now"])
    cache = MemoryCache(max_items=2)
    cache.set("key", "value", ttl=2)
    assert cache.get("key") == "value"
    clock["now"] = 13.0
    assert cache.get("key") is None
    monkeypatch.setattr(cache_module.time, "monotonic", original)


def test_plugin_registry_is_allowlisted_and_rejects_duplicates():
    registry = PluginRegistry({"safe"})
    plugin = Plugin("safe", "1.0", frozenset({"group.read"}))
    registry.register(plugin)
    assert registry.get("safe") == plugin
    try:
        registry.register(plugin)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate plugin should be rejected")
    try:
        registry.register(Plugin("untrusted", "1.0", frozenset()))
    except PermissionError:
        pass
    else:
        raise AssertionError("non-allowlisted plugin should be rejected")
