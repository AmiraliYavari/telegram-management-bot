"""
Configuration — values are read from environment variables.
Copy .env.example to .env and fill in your values.
"""

import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.environ["BOT_TOKEN"]
PROXY_URL: str = os.getenv("PROXY_URL", "")

WARN_LIMIT: int = int(os.getenv("WARN_LIMIT", "3"))
SPAM_THRESHOLD: int = int(os.getenv("SPAM_THRESHOLD", "5"))
SPAM_WINDOW_SEC: int = int(os.getenv("SPAM_WINDOW_SEC", "10"))
DB_PATH: str = os.getenv("DB_PATH", "data/bot.db")
XP_PER_MESSAGE: int = int(os.getenv("XP_PER_MESSAGE", "10"))
XP_COOLDOWN_SEC: int = int(os.getenv("XP_COOLDOWN_SEC", "60"))

# Telegram Bot API request timeouts (seconds).
API_CONNECT_TIMEOUT_SEC: float = float(os.getenv("API_CONNECT_TIMEOUT_SEC", "20"))
API_READ_TIMEOUT_SEC: float = float(os.getenv("API_READ_TIMEOUT_SEC", "30"))
API_WRITE_TIMEOUT_SEC: float = float(os.getenv("API_WRITE_TIMEOUT_SEC", "20"))
API_POOL_TIMEOUT_SEC: float = float(os.getenv("API_POOL_TIMEOUT_SEC", "10"))

# Successful admin checks are cached to avoid one Bot API request per message.
ADMIN_CACHE_TTL_SEC: int = int(os.getenv("ADMIN_CACHE_TTL_SEC", "60"))
