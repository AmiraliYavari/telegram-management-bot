"""
/stats — show top active members in the last 7 days.
"""

from html import escape

from telegram import Update
from telegram.ext import ContextTypes

from utils.database import get_stats
from utils.authorization import authorize


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorize(update, context, "group.stats", audit_action="group.stats"):
        return await update.effective_message.reply_text(
            "⛔ فقط ادمین‌ها می‌تونن آمار ببینن. اگر مشکل شبکه وجود دارد، دوباره تلاش کنید."
        )

    chat_id = update.effective_chat.id
    rows = get_stats(chat_id, days=7)

    if not rows:
        return await update.effective_message.reply_text("📊 هنوز داده‌ای برای نمایش وجود ندارد.")

    medals = ["🥇", "🥈", "🥉"] + ["👤"] * 10
    lines = ["<b>📊 آمار ۷ روز گذشته — فعال‌ترین اعضا</b>\n"]

    for i, row in enumerate(rows):
        name = escape(row["display_name"] or str(row["user_id"]))
        lines.append(f"{medals[i]} <b>{name}</b> — {row['msg_count']} پیام")

    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")
