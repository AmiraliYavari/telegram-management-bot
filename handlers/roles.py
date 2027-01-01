"""Chat-scoped RBAC administration. Only verified Telegram admins may manage roles."""
from __future__ import annotations

from html import escape

from telegram import Update
from telegram.ext import ContextTypes

from utils.database import (
    assign_access_role, create_access_role, get_access_role,
    get_recent_audit_events, get_role_permissions, list_access_roles,
    revoke_access_role, set_role_permissions, write_audit_event,
)
from utils.helpers import is_admin, get_target_user
from utils.rate_limit import allow_action

PERMISSIONS = {
    "moderation.warn", "moderation.unwarn", "moderation.ban",
    "moderation.unban", "moderation.mute", "moderation.unmute",
    "group.stats", "group.settings", "group.schedule",
}


async def _verified_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    chat, user, message = update.effective_chat, update.effective_user, update.effective_message
    if not chat or not user or not message:
        return False
    if not allow_action(context, chat.id, user.id, "rbac.manage", limit=5, window_seconds=10):
        await message.reply_text("⏳ تعداد درخواست‌ها زیاد است؛ کمی بعد تلاش کن.")
        return False
    status = await is_admin(update, context)
    if status is True:
        return True
    write_audit_event(chat.id, user.id, "rbac.manage", "denied")
    await message.reply_text("⛔ مدیریت نقش‌ها فقط برای ادمین‌های اصلی تلگرام مجاز است.")
    return False


async def cmd_role(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _verified_admin(update, context):
        return
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    args = context.args

    if args and args[0].lower() == "list":
        roles = list_access_roles(chat_id)
        lines = [f"• {escape(row['name'])}" for row in roles] or ["هنوز نقشی ساخته نشده است."]
        return await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")

    if len(args) < 2:
        return await update.effective_message.reply_text(
            "دستورها:\n/role create <name>\n/role grant <name> (با ریپلای به کاربر)\n"
            "/role revoke <name> (با ریپلای به کاربر)\n"
            "/role permissions <name> <permission,permission>\n/role show <name>\n/role list"
        )

    action, name = args[0].lower(), args[1].strip().lower()
    if not name or len(name) > 32:
        return await update.effective_message.reply_text("نام نقش باید ۱ تا ۳۲ کاراکتر باشد.")

    if action == "create":
        create_access_role(chat_id, name)
        write_audit_event(chat_id, user_id, "rbac.role.create", "success")
        return await update.effective_message.reply_text(f"✅ نقش <code>{escape(name)}</code> ایجاد شد.", parse_mode="HTML")

    role = get_access_role(chat_id, name)
    if not role:
        return await update.effective_message.reply_text("نقش موردنظر در این گروه وجود ندارد.")

    if action in {"grant", "revoke"}:
        target_id, _ = await get_target_user(update, context)
        if not target_id:
            return await update.effective_message.reply_text("برای این دستور روی پیام کاربر ریپلای کن.")
        if action == "grant":
            assign_access_role(chat_id, target_id, role["id"], user_id)
        else:
            revoke_access_role(chat_id, target_id, role["id"])
        write_audit_event(chat_id, user_id, f"rbac.role.{action}", "success")
        return await update.effective_message.reply_text(
            f"✅ نقش {escape(name)} برای کاربر <code>{target_id}</code> به‌روزرسانی شد.",
            parse_mode="HTML",
        )

    if action == "permissions":
        if len(args) < 3:
            return await update.effective_message.reply_text(
                "مجوزها را با کاما جدا کن. برای دیدن مجوزها: /role show <name>"
            )
        requested = [item.strip() for item in " ".join(args[2:]).split(",") if item.strip()]
        unknown = sorted(set(requested) - PERMISSIONS)
        if unknown:
            return await update.effective_message.reply_text("مجوز ناشناخته: " + ", ".join(unknown))
        set_role_permissions(role["id"], requested)
        write_audit_event(chat_id, user_id, "rbac.role.permissions", "success")
        return await update.effective_message.reply_text("✅ مجوزهای نقش ذخیره شد.")

    if action == "show":
        perms = get_role_permissions(chat_id, name)
        return await update.effective_message.reply_text(
            f"نقش: {escape(name)}\nمجوزها: {', '.join(perms) if perms else 'بدون مجوز'}",
            parse_mode="HTML",
        )

    if action == "list":
        roles = list_access_roles(chat_id)
        lines = [f"• {escape(row['name'])}" for row in roles] or ["هنوز نقشی ساخته نشده است."]
        return await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")

    await update.effective_message.reply_text("عملیات نامعتبر است. /role برای راهنما")


async def cmd_audit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _verified_admin(update, context):
        return
    chat_id = update.effective_chat.id
    try:
        limit = int(context.args[0]) if context.args else 10
    except ValueError:
        return await update.effective_message.reply_text("تعداد باید عدد باشد.")
    if not 1 <= limit <= 30:
        return await update.effective_message.reply_text("تعداد باید بین ۱ تا ۳۰ باشد.")

    rows = get_recent_audit_events(chat_id, limit)
    if not rows:
        return await update.effective_message.reply_text("رویداد ثبت‌شده‌ای وجود ندارد.")
    lines = ["<b>آخرین رویدادهای مدیریتی</b>"]
    for row in rows:
        lines.append(
            f"• <code>{row['actor_id']}</code> | {escape(row['action'])} | "
            f"{escape(row['outcome'])} | {escape(row['created_at'])}"
        )
    await update.effective_message.reply_text("\n".join(lines), parse_mode="HTML")
