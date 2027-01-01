"""Backward-compatible exports from the validated v2 settings layer."""
from core.settings import load_settings

_settings = load_settings()

BOT_TOKEN = _settings.bot_token
PROXY_URL = _settings.proxy_url
DB_PATH = _settings.db_path
WARN_LIMIT = _settings.warn_limit
SPAM_THRESHOLD = _settings.spam_threshold
SPAM_WINDOW_SEC = _settings.spam_window_sec
XP_PER_MESSAGE = _settings.xp_per_message
XP_COOLDOWN_SEC = _settings.xp_cooldown_sec
API_CONNECT_TIMEOUT_SEC = _settings.api_connect_timeout_sec
API_READ_TIMEOUT_SEC = _settings.api_read_timeout_sec
API_WRITE_TIMEOUT_SEC = _settings.api_write_timeout_sec
API_POOL_TIMEOUT_SEC = _settings.api_pool_timeout_sec
ADMIN_CACHE_TTL_SEC = _settings.admin_cache_ttl_sec
LOG_LEVEL = _settings.log_level
