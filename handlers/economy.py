"""
Lightweight XP / leveling system for active members.
"""

from html import escape

from telegram import Update
from telegram.ext import ContextTypes

from utils.database import (
    add_xp, get_user_xp, get_user_rank, get_message_leaderboard,
    get_wallet_balance, claim_daily_reward, transfer_coins,
)
from utils.i18n import t
from config import XP_PER_MESSAGE, XP_COOLDOWN_SEC
from utils.rate_limit import allow_action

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
    if not allow_action(context, chat_id, user.id, "engagement.rank", limit=5, window_seconds=10):
        return await update.effective_message.reply_text("⏳ چند ثانیه بعد دوباره تلاش کن.")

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
    user_id = update.effective_user.id
    if not allow_action(context, chat_id, user_id, "engagement.top", limit=3, window_seconds=10):
        return await update.effective_message.reply_text("⏳ چند ثانیه بعد دوباره تلاش کن.")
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



DAILY_REWARD = 100


async def cmd_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id, user = update.effective_chat.id, update.effective_user
    if not allow_action(context, chat_id, user.id, "economy.wallet", limit=5, window_seconds=10):
        return await update.effective_message.reply_text("⏳ کمی آهسته‌تر؛ چند ثانیه بعد تلاش کن.")
    balance = get_wallet_balance(chat_id, user.id)
    await update.effective_message.reply_text(
        f"👛 موجودی کیف پول شما: <b>{balance:,} سکه</b>",
        parse_mode="HTML",
    )


async def cmd_daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id, user = update.effective_chat.id, update.effective_user
    if not allow_action(context, chat_id, user.id, "economy.daily", limit=2, window_seconds=10):
        return await update.effective_message.reply_text("⏳ کمی آهسته‌تر؛ چند ثانیه بعد تلاش کن.")
    if claim_daily_reward(chat_id, user.id, DAILY_REWARD):
        balance = get_wallet_balance(chat_id, user.id)
        await update.effective_message.reply_text(
            f"🎁 پاداش روزانه {DAILY_REWARD} سکه دریافت کردی. موجودی: {balance:,}",
        )
    else:
        await update.effective_message.reply_text("⏳ پاداش روزانه را قبلاً دریافت کرده‌ای.")


async def cmd_pay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sender = update.effective_user
    if not allow_action(context, update.effective_chat.id, sender.id, "economy.pay", limit=3, window_seconds=30):
        return await update.effective_message.reply_text("⏳ تعداد انتقال‌ها زیاد است؛ کمی بعد تلاش کن.")
    if not update.effective_message.reply_to_message:
        return await update.effective_message.reply_text(
            "برای انتقال سکه، روی پیام گیرنده ریپلای کن و بنویس: /pay <amount>"
        )
    if not context.args:
        return await update.effective_message.reply_text("استفاده: /pay <amount>")
    try:
        amount = int(context.args[0])
    except ValueError:
        return await update.effective_message.reply_text("مقدار باید عدد صحیح باشد.")
    recipient = update.effective_message.reply_to_message.from_user
    if not recipient or recipient.is_bot:
        return await update.effective_message.reply_text("گیرنده معتبر نیست.")
    try:
        success = transfer_coins(update.effective_chat.id, sender.id, recipient.id, amount)
    except ValueError:
        return await update.effective_message.reply_text("مقدار باید مثبت باشد و نمی‌توانی به خودت انتقال بدهی.")
    if not success:
        return await update.effective_message.reply_text("موجودی کافی نیست.")
    await update.effective_message.reply_text(
        f"✅ {amount:,} سکه به {escape(recipient.full_name)} منتقل شد.",
        parse_mode="HTML",
    )
