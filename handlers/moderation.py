"""
Moderation commands: warn, unwarn, ban, unban, mute, unmute
+ automatic link/spam filter.
"""

import re
from html import escape
from datetime import datetime, timedelta

from telegram import Update
from telegram.ext import ContextTypes

from utils.database import (
    add_warning, clear_warnings,
    log_message, recent_message_count
)
from utils.authorization import authorize
from utils.helpers import is_admin, get_target_user, MUTE_PERMISSIONS, FULL_PERMISSIONS
from config import WARN_LIMIT, SPAM_THRESHOLD, SPAM_WINDOW_SEC

URL_RE = re.compile(r"(https?://|t\.me/|@\w{5,})", re.IGNORECASE)


async def cmd_warn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorize(update, context, "moderation.warn", audit_action="moderation.warn"):
        return

    uid, name = await get_target_user(update, context)
    if not uid:
        return await update.message.reply_text("❓ کاربری مشخص نشده. روی پیامش ریپلای کن.")

    reason_args = context.args if update.effective_message.reply_to_message else context.args[1:]
    reason = " ".join(reason_args).strip() or "—"
    safe_name = escape(name or str(uid))
    safe_reason = escape(reason)
    total = add_warning(update.effective_chat.id, uid, reason)

    if total >= WARN_LIMIT:
        await context.bot.ban_chat_member(update.effective_chat.id, uid)
        clear_warnings(update.effective_chat.id, uid)
        await update.message.reply_text(
            f"🚫 <b>{safe_name}</b> بعد از {total} اخطار از گروه بن شد.",
            parse_mode="HTML"
        )
    else:
        await update.message.reply_text(
            f"⚠️ <b>{safe_name}</b> اخطار گرفت ({total}/{WARN_LIMIT})\n📝 دلیل: {safe_reason}",
            parse_mode="HTML"
        )


async def cmd_unwarn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorize(update, context, "moderation.unwarn", audit_action="moderation.unwarn"):
        return
    uid, name = await get_target_user(update, context)
    if not uid:
        return await update.message.reply_text("❓ کاربری مشخص نشده.")
    clear_warnings(update.effective_chat.id, uid)
    await update.message.reply_text(f"✅ همه اخطارهای <b>{escape(name or str(uid))}</b> پاک شد.", parse_mode="HTML")


async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorize(update, context, "moderation.ban", audit_action="moderation.ban"):
        return
    uid, name = await get_target_user(update, context)
    if not uid:
        return await update.message.reply_text("❓ کاربری مشخص نشده.")
    await context.bot.ban_chat_member(update.effective_chat.id, uid)
    await update.message.reply_text(f"🚫 <b>{escape(name or str(uid))}</b> بن شد.", parse_mode="HTML")


async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorize(update, context, "moderation.unban", audit_action="moderation.unban"):
        return
    uid, name = await get_target_user(update, context)
    if not uid:
        return await update.message.reply_text("❓ کاربری مشخص نشده.")
    await context.bot.unban_chat_member(update.effective_chat.id, uid, only_if_banned=True)
    await update.message.reply_text(f"✅ {name} آنبن شد.")


async def cmd_mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorize(update, context, "moderation.mute", audit_action="moderation.mute"):
        return
    uid, name = await get_target_user(update, context)
    if not uid:
        return await update.message.reply_text("❓ کاربری مشخص نشده.")

    until = None
    duration_arg = context.args[-1] if context.args else ""
    match = re.match(r"^(\d+)([mh])$", duration_arg)
    if match:
        amount, unit = int(match.group(1)), match.group(2)
        max_amount = 10080 if unit == "m" else 168
        if not 1 <= amount <= max_amount:
            return await update.message.reply_text("مدت میوت باید مثبت و حداکثر یک هفته باشد.")
        delta = timedelta(minutes=amount) if unit == "m" else timedelta(hours=amount)
        until = datetime.utcnow() + delta

    await context.bot.restrict_chat_member(
        update.effective_chat.id, uid, MUTE_PERMISSIONS, until_date=until
    )
    duration_text = f" به مدت {duration_arg}" if until else ""
    await update.message.reply_text(f"🔇 <b>{escape(name or str(uid))}</b>{duration_text} میوت شد.", parse_mode="HTML")


async def cmd_unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorize(update, context, "moderation.unmute", audit_action="moderation.unmute"):
        return
    uid, name = await get_target_user(update, context)
    if not uid:
        return await update.message.reply_text("❓ کاربری مشخص نشده.")
    await context.bot.restrict_chat_member(update.effective_chat.id, uid, FULL_PERMISSIONS)
    await update.message.reply_text(f"🔊 <b>{escape(name or str(uid))}</b> آنمیوت شد.", parse_mode="HTML")


async def filter_links_and_spam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    user = update.effective_user
    chat = update.effective_chat
    if not msg or not msg.text or not user or not chat:
        return

    chat_id = chat.id
    user_id = user.id
    admin_status = await is_admin(update, context)

    # Do not moderate when the permission check is unavailable. This is safer
    # than accidentally deleting an administrator's message during an outage.
    if admin_status is not False:
        log_message(chat_id, user_id, user.full_name, user.username or "")
        return

    if URL_RE.search(msg.text):
        await msg.delete()
        await context.bot.send_message(
            chat_id,
            f"🔗 {user.mention_html()}, ارسال لینک در این گروه مجاز نیست.",
            parse_mode="HTML"
        )
        add_warning(chat_id, user_id, "ارسال لینک")
        return

    log_message(chat_id, user_id, user.full_name, user.username or "")
    count = recent_message_count(chat_id, user_id, SPAM_WINDOW_SEC)
    if count > SPAM_THRESHOLD:
        until = datetime.utcnow() + timedelta(minutes=5)
        await context.bot.restrict_chat_member(chat_id, user_id, MUTE_PERMISSIONS, until_date=until)
        await context.bot.send_message(
            chat_id,
            f"🚨 {user.mention_html()}, اسپم شناسایی شد. ۵ دقیقه میوت شدی.",
            parse_mode="HTML"
        )
