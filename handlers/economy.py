"""
Lightweight XP / leveling system for active members.
"""

from html import escape

from telegram import Update
from telegram.ext import ContextTypes

from utils.database import add_xp, get_user_xp, get_user_rank, get_message_leaderboard
from utils.i18n import t
from config import XP_PER_MESSAGE, XP_COOLDOWN_SEC

MEDALS = ["🥇", "🥈", "🥉"] + ["👤"] * 10


async def track_xp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if not msg or not msg.text or not update.effective_user:
        return
    if update.effective_user.is_bot:
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    result = add_xp(chat_id, user_id, XP_PER_MESSAGE, XP_COOLDOWN_SEC)
    if result and result["leveled_up"]:
        await context.bot.send_message(
            chat_id,
            t(chat_id, "level_up",
              mention=update.effective_user.mention_html(),
              level=result["level"]),
            parse_mode="HTML"
        )


async def cmd_rank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user

    row = get_user_xp(chat_id, user.id)
    if not row:
        return await update.message.reply_text(t(chat_id, "rank_none"))

    rank = get_user_rank(chat_id, user.id)
    await update.message.reply_text(
        t(chat_id, "rank_title", name=escape(user.full_name)) + "\n" +
        t(chat_id, "rank_line", rank=rank, level=row["level"], xp=row["xp"]),
        parse_mode="HTML"
    )


async def cmd_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    rows = get_message_leaderboard(chat_id, limit=10)

    if not rows:
        return await update.message.reply_text(t(chat_id, "leaderboard_empty"))

    entries = []
    for i, row in enumerate(rows):
        raw_name = row["username"] or row["user_name"] or str(row["user_id"])
        name = f"@{raw_name}" if row["username"] else raw_name
        entries.append(
            t(chat_id, "leaderboard_line",
              medal=MEDALS[i], name=escape(name), count=row["msg_count"])
        )

    text = (
        t(chat_id, "leaderboard_title") + "\n"
        "┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈\n"
        + "\n".join(entries) +
        "\n┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈"
    )
    await update.message.reply_text(text, parse_mode="HTML")
