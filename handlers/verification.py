"""Video selfie verification checks, admin notification, and resubmission workflow for Zodmate."""

from __future__ import annotations

import logging
from typing import Tuple

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, Update
from telegram.constants import ParseMode
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from config import settings
from database import Database
from handlers.common import reject_if_banned_or_restricted, send_main_menu
from i18n import t

logger = logging.getLogger("zodmate.verification")

RESUBMIT_VIDEO = 900


def run_automated_video_checks(
    message: Message,
    min_seconds: int = settings.video_min_seconds,
    max_seconds: int = settings.video_max_seconds,
) -> Tuple[bool, str, str, bool, int, int]:
    """
    Performs automated technical validation on a Telegram video or video_note.

    Note: Telegram Bot API does NOT provide cryptographic proof that a file was
    recorded live on-camera vs. uploaded from a device gallery. Automated biometric
    liveness is NOT claimed unless an external liveness provider is integrated.
    """
    if message.video_note is not None:
        vn = message.video_note
        duration = int(vn.duration or 0)
        file_size = int(vn.file_size or 0)
        if not (min_seconds <= duration <= max_seconds):
            return False, f"Duration {duration}s outside {min_seconds}-{max_seconds}s", vn.file_id, True, duration, file_size
        if file_size <= 0:
            return False, "Empty video note file", vn.file_id, True, duration, file_size
        return True, "Video note format & duration (~5s) passed", vn.file_id, True, duration, file_size

    if message.video is not None:
        vid = message.video
        duration = int(vid.duration or 0)
        file_size = int(vid.file_size or 0)
        if not (min_seconds <= duration <= max_seconds):
            return False, f"Duration {duration}s outside {min_seconds}-{max_seconds}s", vid.file_id, False, duration, file_size
        if file_size <= 0:
            return False, "Empty video file", vid.file_id, False, duration, file_size
        return True, "Video format & duration (~5s) passed", vid.file_id, False, duration, file_size

    return False, "No video or video note attached", "", False, 0, 0


async def notify_admins_of_verification(
    context: ContextTypes.DEFAULT_TYPE,
    verification_id: int,
    user_id: int,
    display_name: str,
    age: int,
    city: str,
    video_file_id: str,
    is_video_note: bool,
    duration: int,
    auto_reason: str,
    is_photo_verification: bool = False,
) -> None:
    db: Database = context.bot_data["db"]
    target_admins = db.get_admin_tg_ids_with_capability("verify")
    if not target_admins:
        logger.warning(
            "No verification admins configured; verification_id=%s queued for manual /admin review.",
            verification_id,
        )
        return

    kind_label = "Photo Verification" if is_photo_verification else "Video Selfie Verification"
    caption = (
        f"<b>New {kind_label} #{verification_id}</b>\n"
        f"Internal User ID: <code>{user_id}</code>\n"
        f"Name: {display_name} ({age}) · {city}\n"
        + ("" if is_photo_verification else f"Duration: {duration}s\n")
        + f"Auto check: {auto_reason}\n\n"
        "<i>Note: Bot API cannot guarantee live camera capture vs gallery upload.</i>"
    )
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "Approve", callback_data=f"admin:ver_approve:{verification_id}"
                ),
                InlineKeyboardButton(
                    "Reject", callback_data=f"admin:ver_reject:{verification_id}"
                ),
            ]
        ]
    )

    for admin_tg_id in target_admins:
        try:
            if not video_file_id:
                await context.bot.send_message(
                    chat_id=admin_tg_id,
                    text=caption,
                    reply_markup=keyboard,
                    parse_mode=ParseMode.HTML,
                )
            elif is_photo_verification:
                await context.bot.send_photo(
                    chat_id=admin_tg_id,
                    photo=video_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=ParseMode.HTML,
                )
            elif is_video_note:
                await context.bot.send_video_note(
                    chat_id=admin_tg_id, video_note=video_file_id
                )
                await context.bot.send_message(
                    chat_id=admin_tg_id,
                    text=caption,
                    reply_markup=keyboard,
                    parse_mode=ParseMode.HTML,
                )
            else:
                await context.bot.send_video(
                    chat_id=admin_tg_id,
                    video=video_file_id,
                    caption=caption,
                    reply_markup=keyboard,
                    parse_mode=ParseMode.HTML,
                )
        except Exception as exc:
            logger.error("Failed notifying admin %s: %s", admin_tg_id, exc)


async def start_resubmit_verification(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return ConversationHandler.END
    if await reject_if_banned_or_restricted(
        update, context, db, tg_user.id, allow_restricted=True
    ):
        return ConversationHandler.END
    user = db.get_user_by_tg_id(tg_user.id)
    if not user or not user["registration_complete"]:
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="Please complete registration first with /start.",
            )
        return ConversationHandler.END

    lang = user.get("language", "en")
    prompt = t(lang, "ask_video_selfie")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(prompt, parse_mode=ParseMode.HTML)
    elif update.message:
        await update.message.reply_text(prompt, parse_mode=ParseMode.HTML)
    return RESUBMIT_VIDEO


async def receive_resubmitted_video(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message:
        return ConversationHandler.END
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")

    passed, reason, file_id, is_vn, duration, size = run_automated_video_checks(message)
    if not file_id:
        await message.reply_text(t(lang, "invalid_video"), parse_mode=ParseMode.HTML)
        return RESUBMIT_VIDEO
    if not passed:
        await message.reply_text(
            t(lang, "video_too_short_or_long", duration=duration),
            parse_mode=ParseMode.HTML,
        )
        return RESUBMIT_VIDEO

    ver_id = db.submit_verification(
        user_id=user["id"],
        video_file_id=file_id,
        is_video_note=is_vn,
        duration_seconds=duration,
        file_size=size,
        auto_check_passed=passed,
        auto_check_reason=reason,
    )
    await notify_admins_of_verification(
        context=context,
        verification_id=ver_id,
        user_id=user["id"],
        display_name=user["display_name"] or "Member",
        age=user["age"] or 18,
        city=user["city"] or "",
        video_file_id=file_id,
        is_video_note=is_vn,
        duration=duration,
        auto_reason=reason,
    )
    await message.reply_text(
        t(lang, "verification_submitted", duration=duration),
        parse_mode=ParseMode.HTML,
    )
    await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


async def cancel_resubmit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if tg_user:
        user = db.get_user_by_tg_id(tg_user.id)
        lang = user.get("language", "en") if user else "en"
        if update.message:
            await update.message.reply_text(t(lang, "cancelled"))
        await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


def build_verification_resubmit_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("verify", start_resubmit_verification),
            CallbackQueryHandler(start_resubmit_verification, pattern=r"^menu:verify$"),
        ],
        states={
            RESUBMIT_VIDEO: [
                MessageHandler(
                    filters.VIDEO | filters.VIDEO_NOTE, receive_resubmitted_video
                ),
                MessageHandler(
                    filters.ALL & ~filters.COMMAND,
                    lambda u, c: _invalid_video_prompt(u, c),
                ),
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel_resubmit)],
        allow_reentry=True,
    )


async def _invalid_video_prompt(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    lang = "en"
    if tg_user:
        u = db.get_user_by_tg_id(tg_user.id)
        if u:
            lang = u.get("language", "en")
    if update.message:
        await update.message.reply_text(t(lang, "invalid_video"), parse_mode=ParseMode.HTML)
    return RESUBMIT_VIDEO
