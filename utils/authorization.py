"""Centralized chat-scoped authorization for Telegram actions."""
from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from utils.helpers import is_admin
from utils.database import user_has_permission, write_audit_event
from utils.rate_limit import allow_action


async def has_permission(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    permission: str,
) -> bool | None:
    """Return True/False; None means Telegram could not verify admin status.

    Telegram administrators retain the legacy full-admin behavior. Custom
    permissions are granted explicitly and scoped to one chat. Network errors
    fail closed for privileged actions.
    """
    chat, user = update.effective_chat, update.effective_user
    if not chat or not user:
        return False

    telegram_admin = await is_admin(update, context)
    if telegram_admin is True:
        return True
    if telegram_admin is None:
        return None

    return user_has_permission(chat.id, user.id, permission)


async def authorize(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    permission: str,
    *,
    audit_action: str | None = None,
) -> bool:
    """Check permission, audit the decision, and send a safe denial message."""
    chat, user, message = update.effective_chat, update.effective_user, update.effective_message
    if chat and user and not allow_action(context, chat.id, user.id, permission, limit=6, window_seconds=10):
        if message:
            await message.reply_text("⏳ تعداد درخواست‌ها زیاد است؛ چند لحظه بعد دوباره تلاش کن.")
        return False
    allowed = await has_permission(update, context, permission)
    if chat and user and audit_action:
        write_audit_event(
            chat_id=chat.id,
            actor_id=user.id,
            action=audit_action,
            outcome="allowed" if allowed is True else "denied",
        )
    if allowed is True:
        return True
    if message:
        await message.reply_text(
            "⛔ دسترسی کافی ندارید یا امکان بررسی مجوزها وجود ندارد. لطفاً بعداً تلاش کنید."
        )
    return False
