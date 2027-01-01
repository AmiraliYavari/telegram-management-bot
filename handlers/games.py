"""Lightweight quiz and word-guessing mini-games.

Active rounds are intentionally process-local and expire automatically. A bot
restart clears rounds; reward writes are still idempotent in the database.
"""
from __future__ import annotations

import random
import time
from uuid import uuid4

from telegram import Update
from telegram.ext import ContextTypes

from utils.database import award_game_reward
from utils.rate_limit import allow_action

QUESTIONS = (
    ("کدام ساختار داده برای نگهداری زوج‌های کلید-مقدار مناسب است؟", ("List", "Dictionary", "Tuple", "Set"), 2),
    ("خروجی len('Python') چند است؟", ("5", "6", "7", "8"), 2),
    ("کدام مورد یک زبان برنامه‌نویسی است؟", ("HTML", "CSS", "Python", "JSON"), 3),
    ("در پایتون برای تعریف تابع از کدام کلمه استفاده می‌شود؟", ("func", "def", "function", "fn"), 2),
    ("کدام نوع داده برای True و False استفاده می‌شود؟", ("int", "str", "bool", "list"), 3),
    ("کدام ساختار برای جلوگیری از عضو تکراری مناسب است؟", ("set", "list", "tuple", "str"), 1),
)
WORDS = ("python", "database", "security", "compiler", "network", "variable", "function")


def _games(context: ContextTypes.DEFAULT_TYPE) -> dict:
    return context.application.bot_data.setdefault("active_games", {})


async def cmd_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id, user_id = update.effective_chat.id, update.effective_user.id
    if not allow_action(context, chat_id, user_id, "game.quiz", limit=2, window_seconds=15):
        return await update.effective_message.reply_text("⏳ کمی بعد دوباره تلاش کن.")
    games = _games(context)
    key = ("quiz", chat_id)
    current = games.get(key)
    if current and not current["finished"] and current["expires"] > time.monotonic():
        return await update.effective_message.reply_text("یک مسابقه فعال وجود دارد؛ با /answer 1 تا 4 پاسخ بده.")
    question, options, answer = random.choice(QUESTIONS)
    game_id = f"quiz:{chat_id}:{uuid4().hex}"
    games[key] = {
        "id": game_id,
        "answer": answer,
        "expires": time.monotonic() + 90,
        "finished": False,
    }
    lines = ["🧠 <b>کوییز جدید</b>", question]
    lines.extend(f"{index}. {option}" for index, option in enumerate(options, start=1))
    lines.append("\nاولین پاسخ درست: ۳۰ سکه | زمان: ۹۰ ثانیه | پاسخ: /answer <number>")
    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")


async def cmd_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id, user_id = update.effective_chat.id, update.effective_user.id
    if not allow_action(context, chat_id, user_id, "game.answer", limit=5, window_seconds=10):
        return await update.effective_message.reply_text("⏳ پاسخ‌هایت بیش از حد سریع هستند.")
    if not context.args or not context.args[0].isdigit() or int(context.args[0]) not in range(1, 5):
        return await update.effective_message.reply_text("پاسخ باید عددی بین ۱ تا ۴ باشد: /answer 2")
    game = _games(context).get(("quiz", chat_id))
    if not game or game["finished"] or game["expires"] <= time.monotonic():
        return await update.effective_message.reply_text("کوییز فعالی وجود ندارد؛ /quiz را اجرا کن.")
    if int(context.args[0]) != game["answer"]:
        return await update.effective_message.reply_text("❌ پاسخ درست نیست؛ دوباره امتحان کن.")
    game["finished"] = True
    awarded = award_game_reward(game["id"], chat_id, user_id, 30)
    if awarded:
        await update.effective_message.reply_text("✅ درست بود! ۳۰ سکه به کیف پولت اضافه شد.")
    else:
        await update.effective_message.reply_text("این دور قبلاً جایزه گرفته است.")


async def cmd_word(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id, user_id = update.effective_chat.id, update.effective_user.id
    if not allow_action(context, chat_id, user_id, "game.word", limit=3, window_seconds=15):
        return await update.effective_message.reply_text("⏳ کمی بعد دوباره تلاش کن.")
    args = context.args
    games = _games(context)
    key = ("word", chat_id)

    if not args or args[0].lower() == "start":
        word = random.choice(WORDS)
        games[key] = {
            "id": f"word:{chat_id}:{uuid4().hex}",
            "word": word,
            "guessed": set(),
            "attempts": 7,
            "expires": time.monotonic() + 180,
            "finished": False,
        }
        masked = " ".join("_" for _ in word)
        return await update.effective_message.reply_text(
            f"🔤 بازی حدس کلمه شروع شد.\nکلمه {len(word)} حرف دارد: {masked}\n"
            "۷ فرصت داری. حرف را با /word guess <letter> حدس بزن."
        )

    game = games.get(key)
    if not game or game["finished"] or game["expires"] <= time.monotonic():
        return await update.effective_message.reply_text("بازی فعالی وجود ندارد؛ /word start را اجرا کن.")
    if len(args) != 2 or args[0].lower() != "guess" or len(args[1]) != 1 or not args[1].isalpha():
        return await update.effective_message.reply_text("استفاده: /word guess <letter>")
    letter = args[1].lower()
    if letter in game["guessed"]:
        return await update.effective_message.reply_text("این حرف را قبلاً امتحان کرده‌ای.")
    game["guessed"].add(letter)
    if letter not in game["word"]:
        game["attempts"] -= 1
    masked = " ".join(char if char in game["guessed"] else "_" for char in game["word"])
    if "_" not in masked:
        game["finished"] = True
        award_game_reward(game["id"], chat_id, user_id, 40)
        return await update.effective_message.reply_text(f"🏆 برنده شدی! کلمه {game['word']} بود؛ ۴۰ سکه گرفتی.")
    if game["attempts"] <= 0:
        game["finished"] = True
        return await update.effective_message.reply_text(f"فرصت‌ها تمام شد. کلمه {game['word']} بود.")
    await update.effective_message.reply_text(
        f"{masked}\nفرصت باقی‌مانده: {game['attempts']} | حروف: {', '.join(sorted(game['guessed']))}"
    )
