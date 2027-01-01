"""Community economy, daily quest, and achievement commands."""
from __future__ import annotations

from html import escape

from telegram import Update
from telegram.ext import ContextTypes

from utils.database import (
    buy_shop_item,
    claim_activity_quest,
    get_activity_quest_progress,
    get_inventory,
    get_shop_items,
    get_user_achievements,
    refresh_user_achievements,
)
from utils.rate_limit import allow_action


async def cmd_shop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not allow_action(context, update.effective_chat.id, update.effective_user.id, "economy.shop", limit=5, window_seconds=15):
        return await update.effective_message.reply_text("⏳ چند ثانیه بعد دوباره تلاش کن.")
    rows = get_shop_items()
    if not rows:
        return await update.effective_message.reply_text("فروشگاه فعلاً خالی است.")
    lines = ["<b>🛍 فروشگاه کامیونیتی</b>"]
    for row in rows:
        lines.append(
            f"• <code>{escape(row['item_code'])}</code> — "
            f"<b>{escape(row['title'])}</b> — {row['price']:,} سکه\n"
            f"  {escape(row['description'])}"
        )
    lines.append("\nخرید: /buy <item_code> [quantity]")
    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")


async def cmd_buy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user, chat = update.effective_user, update.effective_chat
    if not allow_action(context, chat.id, user.id, "economy.buy", limit=3, window_seconds=20):
        return await update.effective_message.reply_text("⏳ درخواست خرید زیاد است؛ کمی بعد تلاش کن.")
    if not context.args:
        return await update.effective_message.reply_text("استفاده: /buy <item_code> [quantity]")
    try:
        quantity = int(context.args[1]) if len(context.args) > 1 else 1
        success, status = buy_shop_item(chat.id, user.id, context.args[0], quantity)
    except ValueError:
        return await update.effective_message.reply_text("تعداد باید بین ۱ تا ۵ باشد.")
    if status == "not_found":
        return await update.effective_message.reply_text("این کالا وجود ندارد.")
    if status == "insufficient_funds":
        return await update.effective_message.reply_text("موجودی کیف پول کافی نیست.")
    if success:
        await update.effective_message.reply_text("✅ خرید انجام شد. برای دیدن کالاها /inventory را بزن.")


async def cmd_inventory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not allow_action(context, update.effective_chat.id, update.effective_user.id, "economy.inventory", limit=5, window_seconds=15):
        return await update.effective_message.reply_text("⏳ چند ثانیه بعد دوباره تلاش کن.")
    rows = get_inventory(update.effective_chat.id, update.effective_user.id)
    if not rows:
        return await update.effective_message.reply_text("کوله‌پشتی شما خالی است.")
    lines = ["<b>🎒 کوله‌پشتی</b>"]
    lines.extend(
        f"• {escape(row['title'])} (<code>{escape(row['item_code'])}</code>) × {row['quantity']}"
        for row in rows
    )
    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")


async def cmd_quest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user, chat = update.effective_user, update.effective_chat
    if not allow_action(context, chat.id, user.id, "engagement.quest", limit=3, window_seconds=15):
        return await update.effective_message.reply_text("⏳ چند لحظه بعد دوباره تلاش کن.")
    progress = get_activity_quest_progress(chat.id, user.id)
    result = claim_activity_quest(chat.id, user.id, required_messages=20, reward=50)
    if result == "claimed":
        return await update.effective_message.reply_text("🎯 مأموریت روزانه تکمیل شد؛ ۵۰ سکه دریافت کردی.")
    if result == "already_claimed":
        return await update.effective_message.reply_text("✅ پاداش مأموریت امروز را قبلاً گرفته‌ای.")
    await update.effective_message.reply_text(
        f"🎯 مأموریت روزانه: در ۲۴ ساعت اخیر ۲۰ پیام بفرست.\nپیشرفت: {min(progress, 20)}/20\nپاداش: ۵۰ سکه"
    )


async def cmd_achievements(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id, user_id = update.effective_chat.id, update.effective_user.id
    if not allow_action(context, chat_id, user_id, "engagement.achievements", limit=5, window_seconds=15):
        return await update.effective_message.reply_text("⏳ چند ثانیه بعد دوباره تلاش کن.")
    refresh_user_achievements(chat_id, user_id)
    rows = get_user_achievements(chat_id, user_id)
    if not rows:
        return await update.effective_message.reply_text("هنوز Achievement باز نکرده‌ای.")
    lines = ["<b>🏅 دستاوردهای تو</b>"]
    lines.extend(f"• <b>{escape(row['title'])}</b> — {escape(row['description'])}" for row in rows)
    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")
