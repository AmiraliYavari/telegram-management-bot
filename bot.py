"""
🤖 Telegram Admin Bot
Main entry point
"""

import logging
import os
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    ChatMemberHandler, AIORateLimiter, filters
)
from handlers.welcome import welcome_new_member
from handlers.moderation import (
    cmd_warn, cmd_unwarn, cmd_ban, cmd_unban,
    cmd_mute, cmd_unmute, filter_links_and_spam
)
from handlers.stats import cmd_stats
from handlers.schedule import cmd_open, cmd_close, cmd_schedule
from handlers.language import cmd_setlang, cmd_setwelcome
from handlers.economy import track_xp, cmd_rank, cmd_top, cmd_wallet, cmd_daily, cmd_pay
from handlers.roles import cmd_role, cmd_audit
from handlers.community import cmd_shop, cmd_buy, cmd_inventory, cmd_quest, cmd_achievements
from handlers.games import cmd_quiz, cmd_answer, cmd_word
from utils.database import init_db
from config import (
    BOT_TOKEN, PROXY_URL, LOG_LEVEL,
    API_CONNECT_TIMEOUT_SEC, API_READ_TIMEOUT_SEC,
    API_WRITE_TIMEOUT_SEC, API_POOL_TIMEOUT_SEC,
)
from core.logging import configure_logging
from core.plugins import PluginRegistry

configure_logging(LOG_LEVEL)
logger = logging.getLogger(__name__)


async def _post_init(application):
    registry = application.bot_data.get("plugin_registry")
    if registry is not None:
        registry.start(application)
        logger.info("Plugin registry initialized (%d plugins)", len(registry.list()))


async def _post_shutdown(application):
    registry = application.bot_data.get("plugin_registry")
    if registry is not None:
        try:
            registry.stop()
        except Exception as exc:
            logger.error("Plugin shutdown error (type=%s)", type(exc).__name__)


def main():
    init_db()
    logger.info("✅ Database initialized")

    builder = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .rate_limiter(AIORateLimiter(overall_max_rate=25, group_max_rate=18))
        .connect_timeout(API_CONNECT_TIMEOUT_SEC)
        .read_timeout(API_READ_TIMEOUT_SEC)
        .write_timeout(API_WRITE_TIMEOUT_SEC)
        .pool_timeout(API_POOL_TIMEOUT_SEC)
        .get_updates_connect_timeout(API_CONNECT_TIMEOUT_SEC)
        .get_updates_read_timeout(API_READ_TIMEOUT_SEC)
        .get_updates_write_timeout(API_WRITE_TIMEOUT_SEC)
        .get_updates_pool_timeout(API_POOL_TIMEOUT_SEC)
    )

    if PROXY_URL:
        builder = builder.proxy(PROXY_URL).get_updates_proxy(PROXY_URL)
        logger.info("🔗 Telegram proxy configured")

    app = builder.build()
    enabled_plugins = {
        name.strip() for name in os.getenv("ENABLED_PLUGINS", "").split(",")
        if name.strip()
    }
    app.bot_data["plugin_registry"] = PluginRegistry(enabled_plugins)

    async def handle_error(update, context):
        logger.error(
            "Unhandled update error (type=%s)",
            type(context.error).__name__ if context.error else "unknown",
        )

    app.add_error_handler(handle_error)

    app.add_handler(ChatMemberHandler(welcome_new_member, ChatMemberHandler.CHAT_MEMBER))

    app.add_handler(CommandHandler("warn", cmd_warn))
    app.add_handler(CommandHandler("unwarn", cmd_unwarn))
    app.add_handler(CommandHandler("ban", cmd_ban))
    app.add_handler(CommandHandler("unban", cmd_unban))
    app.add_handler(CommandHandler("mute", cmd_mute))
    app.add_handler(CommandHandler("unmute", cmd_unmute))

    app.add_handler(CommandHandler("stats", cmd_stats))

    app.add_handler(CommandHandler("open", cmd_open))
    app.add_handler(CommandHandler("close", cmd_close))
    app.add_handler(CommandHandler("schedule", cmd_schedule))

    app.add_handler(CommandHandler("setlang", cmd_setlang))
    app.add_handler(CommandHandler("setwelcome", cmd_setwelcome))

    app.add_handler(CommandHandler("rank", cmd_rank))
    app.add_handler(CommandHandler("top", cmd_top))
    app.add_handler(CommandHandler("wallet", cmd_wallet))
    app.add_handler(CommandHandler("daily", cmd_daily))
    app.add_handler(CommandHandler("pay", cmd_pay))

    app.add_handler(CommandHandler("role", cmd_role))
    app.add_handler(CommandHandler("audit", cmd_audit))

    app.add_handler(CommandHandler("shop", cmd_shop))
    app.add_handler(CommandHandler("buy", cmd_buy))
    app.add_handler(CommandHandler("inventory", cmd_inventory))
    app.add_handler(CommandHandler("quest", cmd_quest))
    app.add_handler(CommandHandler("achievements", cmd_achievements))

    app.add_handler(CommandHandler("quiz", cmd_quiz))
    app.add_handler(CommandHandler("answer", cmd_answer))
    app.add_handler(CommandHandler("word", cmd_word))

    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, filter_links_and_spam))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, track_xp), group=1
    )

    logger.info("🚀 Bot is running...")
    app.run_polling(allowed_updates=["message", "chat_member"])


if __name__ == "__main__":
    main()
