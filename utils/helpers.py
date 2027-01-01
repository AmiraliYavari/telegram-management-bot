"""
Shared helper functions.
"""

import logging
import time

from telegram import Update, ChatPermissions
from telegram.error import NetworkError, TelegramError, TimedOut
from telegram.ext import ContextTypes

from config import ADMIN_CACHE_TTL_SEC

logger = logging.getLogger(__name__)

# (chat_id, user_id) -> (is_admin, checked_at_monotonic)
_ADMIN_CACHE: dict[tuple[int, int], tuple[bool, float]] = {}


def invalidate_admin_cache(chat_id: int, user_id: int) -> None:
    """Invalidate a cached permission after a chat-member update."""
    _ADMIN_CACHE.pop((chat_id, user_id), None)


async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool | None:
    """
    Return True/False for a verified permission check, or None when Telegram
    cannot be reached. None lets callers fail closed for commands and fail
    open for automatic moderation, avoiding accidental action on admins.
    """
    user = update.effective_user
    chat = update.effective_chat
    if not user or not chat:
        return False

    key = (chat.id, user.id)
    now = time.monotonic()
    cached = _ADMIN_CACHE.get(key)
    if cached and now - cached[1] < ADMIN_CACHE_TTL_SEC:
        return cached[0]

    try:
        member = await context.bot.get_chat_member(chat_id=chat.id, user_id=user.id)
    except (TimedOut, NetworkError):
        logger.warning("Admin check timed out or network failed (chat_id=%s, user_id=%s)", chat.id, user.id)
        return None
    except TelegramError:
        logger.exception("Telegram rejected admin check (chat_id=%s, user_id=%s)", chat.id, user.id)
        return None

    result = member.status in ("administrator", "creator")
    _ADMIN_CACHE[key] = (result, now)
    return result


async def get_target_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Resolve the target user from a reply or a numeric Telegram user ID.
    Returns (user_id, first_name) or (None, None).
    """
    msg = update.effective_message

    if msg and msg.reply_to_message and msg.reply_to_message.from_user:
        user = msg.reply_to_message.from_user
        return user.id, user.first_name

    if context.args:
        arg = context.args[0].lstrip("@")
        try:
            uid = int(arg)
        except ValueError:
            return None, None

        try:
            member = await context.bot.get_chat_member(update.effective_chat.id, uid)
            return uid, member.user.first_name
        except TelegramError:
            logger.exception("Could not resolve target user_id=%s", uid)

    return None, None


FULL_PERMISSIONS = ChatPermissions(
    can_send_messages=True,
    can_send_polls=True,
    can_send_other_messages=True,
    can_add_web_page_previews=True,
    can_change_info=False,
    can_invite_users=True,
    can_pin_messages=False,
)

MUTE_PERMISSIONS = ChatPermissions(can_send_messages=False)
