"""
Welcome new members with a friendly message.
"""

from html import escape\n\nfrom telegram import Update, ChatMemberUpdated
from telegram.ext import ContextTypes
from telegram.constants import ChatMemberStatus

from utils.database import get_welcome_message
from utils.helpers import invalidate_admin_cache
from utils.i18n import t


def _extract_status_change(update: ChatMemberUpdated):
    return update.old_chat_member.status, update.new_chat_member.status


async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    result = update.chat_member
    if not result:
        return

    invalidate_admin_cache(result.chat.id, result.new_chat_member.user.id)

    old_status, new_status = _extract_status_change(result)
    if old_status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED) and \
       new_status == ChatMemberStatus.MEMBER:

        user = result.new_chat_member.user
        chat = result.chat

        custom = get_welcome_message(chat.id)
        if custom:
            text = custom.format(name=escape(user.first_name), chat_title=escape(chat.title or ""))
        else:
            text = t(
                chat.id, "welcome_default",
                mention=user.mention_html(), chat_title=escape(chat.title or "")
            )

        await context.bot.send_message(chat_id=chat.id, text=text, parse_mode="HTML")
