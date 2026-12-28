"""Mandatory 10-step onboarding & 18+ privacy consent flow for Zodmate."""

from __future__ import annotations

import logging
from typing import List

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from database import Database
from handlers.common import (
    reject_if_banned_or_restricted,
    safe_edit_reply_markup,
    send_main_menu,
)
from handlers.verification import (
    notify_admins_of_verification,
    run_automated_video_checks,
)
from i18n import GENDER_CODES, HOBBY_PRESETS, INTEREST_CODES, PURPOSE_CODES, t

logger = logging.getLogger("zodmate.onboarding")

(
    STATE_LANGUAGE,
    STATE_PRIVACY,
    STATE_PHOTO,
    STATE_NAME,
    STATE_AGE,
    STATE_GENDER,
    STATE_INTEREST,
    STATE_CITY,
    STATE_BIO,
    STATE_PURPOSES,
    STATE_HOBBIES,
    STATE_MIN_AGE,
    STATE_MAX_AGE,
    STATE_VIDEO,
) = range(14)


def validate_age_18_plus(raw_text: str) -> tuple[bool, int | None, str]:
    cleaned = raw_text.strip()
    if not cleaned.isdigit():
        return False, None, "invalid_age"
    age = int(cleaned)
    if age < 18:
        return False, age, "underage_error"
    if age > 99:
        return False, age, "invalid_age"
    return True, age, ""


def _purposes_keyboard(lang: str, selected: List[str]) -> InlineKeyboardMarkup:
    rows = []
    for code in PURPOSE_CODES:
        prefix = "✅ " if code in selected else "⬜ "
        rows.append(
            [
                InlineKeyboardButton(
                    prefix + t(lang, f"purpose_{code}"),
                    callback_data=f"onb_purpose:{code}",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(
                t(lang, "btn_confirm_purposes"), callback_data="onb_purpose_done"
            )
        ]
    )
    return InlineKeyboardMarkup(rows)


def _hobbies_keyboard(lang: str, selected: List[str]) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    pair: List[InlineKeyboardButton] = []
    for hobby in HOBBY_PRESETS:
        prefix = "✅ " if hobby in selected else "⬜ "
        pair.append(
            InlineKeyboardButton(
                f"{prefix}{hobby}",
                callback_data=f"onb_hobby:{hobby}",
            )
        )
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append(
        [
            InlineKeyboardButton(
                t(lang, "btn_confirm_hobbies"), callback_data="onb_hobby_done"
            )
        ]
    )
    return InlineKeyboardMarkup(rows)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user or not update.message:
        return ConversationHandler.END

    # Prevent banned identifiers from re-registering with the same Telegram ID or username
    ban_rec = db.is_telegram_id_banned(tg_user.id, tg_user.username)
    if ban_rec:
        await update.message.reply_text(
            t("en", "banned_notice", reason=ban_rec.get("reason") or "Platform safety violation"),
            parse_mode=ParseMode.HTML,
        )
        return ConversationHandler.END

    user = db.upsert_user_start(tg_user.id, telegram_username=tg_user.username)
    if await reject_if_banned_or_restricted(
        update, context, db, tg_user.id, allow_restricted=True
    ):
        return ConversationHandler.END

    if user["registration_complete"]:
        await send_main_menu(update, context, db, tg_user.id)
        return ConversationHandler.END

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("English", callback_data="onb_lang:en"),
                InlineKeyboardButton("አማርኛ", callback_data="onb_lang:am"),
            ],
            [
                InlineKeyboardButton("Español", callback_data="onb_lang:es"),
                InlineKeyboardButton("العربية", callback_data="onb_lang:ar"),
            ],
            [
                InlineKeyboardButton("中文", callback_data="onb_lang:zh"),
                InlineKeyboardButton("Français", callback_data="onb_lang:fr"),
            ],
        ]
    )
    await update.message.reply_text(
        t("en", "choose_language"), reply_markup=keyboard, parse_mode=ParseMode.HTML
    )
    return STATE_LANGUAGE


async def on_language_chosen(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    lang = query.data.split(":", 1)[1]
    db: Database = context.bot_data["db"]
    db.update_user_fields(update.effective_user.id, language=lang)
    db.touch_user_activity(update.effective_user.id, update.effective_user.username)
    context.user_data["onb_lang"] = lang

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(lang, "btn_accept_privacy"), callback_data="onb_privacy:accept"
                )
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_decline_privacy"), callback_data="onb_privacy:decline"
                )
            ],
        ]
    )
    await query.edit_message_text(
        t(lang, "privacy_notice"), reply_markup=keyboard, parse_mode=ParseMode.HTML
    )
    return STATE_PRIVACY


async def on_privacy_decision(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    decision = query.data.split(":", 1)[1]
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")

    if decision != "accept":
        await query.edit_message_text(t(lang, "privacy_declined"))
        return ConversationHandler.END

    db.update_user_fields(update.effective_user.id, accepted_privacy=1)
    ps = db.get_platform_settings()
    photo_mode = ps.get("onboarding_photo_mode", "required")
    if photo_mode == "off":
        db.update_user_fields(update.effective_user.id, photo_file_id=None)
        await query.edit_message_text(t(lang, "ask_name"), parse_mode=ParseMode.HTML)
        return STATE_NAME
    if photo_mode == "optional":
        skip_kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_skip_photo"), callback_data="onb_photo:skip")]]
        )
        await query.edit_message_text(
            t(lang, "ask_photo"), reply_markup=skip_kb, parse_mode=ParseMode.HTML
        )
        return STATE_PHOTO

    await query.edit_message_text(t(lang, "ask_photo"), parse_mode=ParseMode.HTML)
    return STATE_PHOTO


async def on_photo_skipped(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    db: Database = context.bot_data["db"]
    user = db.update_user_fields(update.effective_user.id, photo_file_id=None)
    lang = (user or {}).get("language", "en")
    await query.edit_message_text(t(lang, "ask_name"), parse_mode=ParseMode.HTML)
    return STATE_NAME


async def on_photo_received(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message:
        return ConversationHandler.END
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")

    if not message.photo:
        await message.reply_text(t(lang, "invalid_photo"))
        return STATE_PHOTO

    photo_file_id = message.photo[-1].file_id
    db.update_user_fields(tg_user.id, photo_file_id=photo_file_id)
    await message.reply_text(t(lang, "ask_name"), parse_mode=ParseMode.HTML)
    return STATE_NAME


async def on_name_received(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_NAME
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")

    name = message.text.strip()
    if not (2 <= len(name) <= 40):
        await message.reply_text(t(lang, "invalid_name"))
        return STATE_NAME

    db.update_user_fields(tg_user.id, display_name=name)
    await message.reply_text(t(lang, "ask_age"), parse_mode=ParseMode.HTML)
    return STATE_AGE


async def on_age_received(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_AGE
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")

    ok, age, err_key = validate_age_18_plus(message.text)
    if not ok or age is None:
        await message.reply_text(t(lang, err_key))
        return STATE_AGE

    db.update_user_fields(tg_user.id, age=age)
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(lang, f"gender_{code}"), callback_data=f"onb_gender:{code}"
                )
                for code in GENDER_CODES
            ]
        ]
    )
    await message.reply_text(
        t(lang, "ask_gender"), reply_markup=keyboard, parse_mode=ParseMode.HTML
    )
    return STATE_GENDER


async def on_gender_chosen(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    gender = query.data.split(":", 1)[1]
    db: Database = context.bot_data["db"]
    user = db.update_user_fields(update.effective_user.id, gender=gender)
    lang = (user or {}).get("language", "en")

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(lang, f"interest_{code}"), callback_data=f"onb_interest:{code}"
                )
                for code in INTEREST_CODES
            ]
        ]
    )
    await query.edit_message_text(
        t(lang, "ask_interested_in"), reply_markup=keyboard, parse_mode=ParseMode.HTML
    )
    return STATE_INTEREST


async def on_interest_chosen(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    interested_in = query.data.split(":", 1)[1]
    db: Database = context.bot_data["db"]
    user = db.update_user_fields(
        update.effective_user.id, interested_in=interested_in
    )
    lang = (user or {}).get("language", "en")
    await query.edit_message_text(t(lang, "ask_city"), parse_mode=ParseMode.HTML)
    return STATE_CITY


async def on_city_received(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_CITY
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")

    city = message.text.strip()
    if not (2 <= len(city) <= 60):
        await message.reply_text(t(lang, "invalid_city"))
        return STATE_CITY

    db.update_user_fields(tg_user.id, city=city)
    await message.reply_text(t(lang, "ask_bio"), parse_mode=ParseMode.HTML)
    return STATE_BIO


async def on_bio_received(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_BIO
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")

    bio = message.text.strip()
    if not (10 <= len(bio) <= 300):
        await message.reply_text(t(lang, "invalid_bio"))
        return STATE_BIO

    db.update_user_fields(tg_user.id, bio=bio)
    context.user_data["onb_purposes"] = []
    await message.reply_text(
        t(lang, "ask_purposes"),
        reply_markup=_purposes_keyboard(lang, []),
        parse_mode=ParseMode.HTML,
    )
    return STATE_PURPOSES


async def on_purpose_toggled(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    selected: List[str] = list(context.user_data.get("onb_purposes") or [])

    if query.data == "onb_purpose_done":
        if not selected:
            await query.answer(t(lang, "purpose_need_one"), show_alert=True)
            return STATE_PURPOSES
        await query.answer()
        db.update_user_fields(update.effective_user.id, purposes=selected)
        context.user_data["onb_hobbies"] = []
        await query.edit_message_text(
            t(lang, "ask_hobbies"),
            reply_markup=_hobbies_keyboard(lang, []),
            parse_mode=ParseMode.HTML,
        )
        return STATE_HOBBIES

    await query.answer()
    code = query.data.split(":", 1)[1]
    if code in selected:
        selected.remove(code)
    else:
        selected.append(code)
    context.user_data["onb_purposes"] = selected
    await safe_edit_reply_markup(query, reply_markup=_purposes_keyboard(lang, selected))
    return STATE_PURPOSES


async def on_hobby_toggled(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    selected: List[str] = list(context.user_data.get("onb_hobbies") or [])

    if query.data == "onb_hobby_done":
        await query.answer()
        db.update_user_fields(update.effective_user.id, interests=selected)
        await query.edit_message_text(t(lang, "ask_min_age"), parse_mode=ParseMode.HTML)
        return STATE_MIN_AGE

    await query.answer()
    hobby = query.data.split(":", 1)[1]
    if hobby in selected:
        selected.remove(hobby)
    else:
        selected.append(hobby)
    context.user_data["onb_hobbies"] = selected
    await safe_edit_reply_markup(query, reply_markup=_hobbies_keyboard(lang, selected))
    return STATE_HOBBIES


async def on_hobbies_typed(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_HOBBIES
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")
    items = [p.strip()[:30] for p in message.text.split(",") if p.strip()][:10]
    if not items:
        await message.reply_text(t(lang, "ask_hobbies"), parse_mode=ParseMode.HTML)
        return STATE_HOBBIES
    db.update_user_fields(tg_user.id, interests=items)
    await message.reply_text(t(lang, "ask_min_age"), parse_mode=ParseMode.HTML)
    return STATE_MIN_AGE


async def on_min_age_received(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_MIN_AGE
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")

    cleaned = message.text.strip()
    if not cleaned.isdigit() or not (18 <= int(cleaned) <= 99):
        await message.reply_text(
            t(lang, "invalid_age_range", min_val=18, max_val=99)
        )
        return STATE_MIN_AGE

    min_age = int(cleaned)
    context.user_data["onb_min_age"] = min_age
    db.update_user_fields(tg_user.id, min_pref_age=min_age)
    await message.reply_text(
        t(lang, "ask_max_age", min_age=min_age), parse_mode=ParseMode.HTML
    )
    return STATE_MAX_AGE


async def on_max_age_received(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_MAX_AGE
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")
    min_age = int(context.user_data.get("onb_min_age", 18))

    cleaned = message.text.strip()
    if not cleaned.isdigit() or not (min_age <= int(cleaned) <= 99):
        await message.reply_text(
            t(lang, "invalid_age_range", min_val=min_age, max_val=99)
        )
        return STATE_MAX_AGE

    max_age = int(cleaned)
    db.update_user_fields(tg_user.id, max_pref_age=max_age)
    db.touch_user_activity(tg_user.id, tg_user.username)
    ps = db.get_platform_settings()
    ver_mode = ps.get("onboarding_verification_mode", "video")
    if ver_mode == "off":
        db.update_user_fields(
            tg_user.id,
            registration_complete=1,
            verification_note="Verification step bypassed by administrator setting",
        )
        await message.reply_text(
            t(lang, "onboarding_fast_completed"), parse_mode=ParseMode.HTML
        )
        await send_main_menu(update, context, db, tg_user.id)
        return ConversationHandler.END
    if ver_mode == "photo":
        await message.reply_text(
            t(lang, "ask_photo_verification"), parse_mode=ParseMode.HTML
        )
        return STATE_VIDEO

    await message.reply_text(t(lang, "ask_video_selfie"), parse_mode=ParseMode.HTML)
    return STATE_VIDEO


async def on_video_selfie_received(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message:
        return STATE_VIDEO
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")

    passed, reason, file_id, is_vn, duration, size = run_automated_video_checks(message)
    if not file_id:
        await message.reply_text(t(lang, "invalid_video"), parse_mode=ParseMode.HTML)
        return STATE_VIDEO
    if not passed:
        await message.reply_text(
            t(lang, "video_too_short_or_long", duration=duration),
            parse_mode=ParseMode.HTML,
        )
        return STATE_VIDEO

    db.touch_user_activity(tg_user.id, tg_user.username)
    updated = db.update_user_fields(tg_user.id, registration_complete=1)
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
        display_name=(updated or user).get("display_name") or "Member",
        age=(updated or user).get("age") or 18,
        city=(updated or user).get("city") or "",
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


async def on_photo_verification_received(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.photo:
        return STATE_VIDEO
    ps = db.get_platform_settings()
    if ps.get("onboarding_verification_mode", "video") != "photo":
        return await on_invalid_video_during_onboarding(update, context)
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")

    photo = message.photo[-1]
    db.touch_user_activity(tg_user.id, tg_user.username)
    updated = db.update_user_fields(tg_user.id, registration_complete=1)
    ver_id = db.submit_verification(
        user_id=user["id"],
        video_file_id=photo.file_id,
        is_video_note=False,
        duration_seconds=0,
        file_size=int(photo.file_size or 0),
        auto_check_passed=True,
        auto_check_reason="Lightweight photo verification",
    )
    await notify_admins_of_verification(
        context=context,
        verification_id=ver_id,
        user_id=user["id"],
        display_name=(updated or user).get("display_name") or "Member",
        age=(updated or user).get("age") or 18,
        city=(updated or user).get("city") or "",
        video_file_id=photo.file_id,
        is_video_note=False,
        duration=0,
        auto_reason="Lightweight photo verification",
        is_photo_verification=True,
    )
    await message.reply_text(
        t(lang, "verification_submitted", duration=0),
        parse_mode=ParseMode.HTML,
    )
    await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


async def on_invalid_video_during_onboarding(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    lang = "en"
    if tg_user:
        u = db.get_user_by_tg_id(tg_user.id)
        if u:
            lang = u.get("language", "en")
    ver_mode = db.get_platform_settings().get("onboarding_verification_mode", "video")
    if update.message:
        key = "ask_photo_verification" if ver_mode == "photo" else "invalid_video"
        await update.message.reply_text(t(lang, key), parse_mode=ParseMode.HTML)
    return STATE_VIDEO


async def cancel_onboarding(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message:
        await update.message.reply_text("Registration paused. Send /start anytime to continue.")
    return ConversationHandler.END


def build_onboarding_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("start", cmd_start)],
        states={
            STATE_LANGUAGE: [
                CallbackQueryHandler(
                    on_language_chosen, pattern=r"^onb_lang:(en|am|es|ar|zh|fr)$"
                )
            ],
            STATE_PRIVACY: [
                CallbackQueryHandler(
                    on_privacy_decision, pattern=r"^onb_privacy:(accept|decline)$"
                )
            ],
            STATE_PHOTO: [
                CallbackQueryHandler(on_photo_skipped, pattern=r"^onb_photo:skip$"),
                MessageHandler(filters.PHOTO, on_photo_received),
                MessageHandler(
                    filters.ALL & ~filters.COMMAND,
                    lambda u, c: u.message.reply_text(
                        t(
                            (c.bot_data["db"].get_user_by_tg_id(u.effective_user.id) or {}).get(
                                "language", "en"
                            ),
                            "invalid_photo",
                        )
                    )
                    if u.message and u.effective_user
                    else None,
                ),
            ],
            STATE_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, on_name_received)],
            STATE_AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, on_age_received)],
            STATE_GENDER: [
                CallbackQueryHandler(
                    on_gender_chosen, pattern=r"^onb_gender:(woman|man|non_binary)$"
                )
            ],
            STATE_INTEREST: [
                CallbackQueryHandler(
                    on_interest_chosen, pattern=r"^onb_interest:(women|men|everyone)$"
                )
            ],
            STATE_CITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, on_city_received)],
            STATE_BIO: [MessageHandler(filters.TEXT & ~filters.COMMAND, on_bio_received)],
            STATE_PURPOSES: [
                CallbackQueryHandler(
                    on_purpose_toggled, pattern=r"^onb_purpose(:[a-z_]+|_done)$"
                )
            ],
            STATE_HOBBIES: [
                CallbackQueryHandler(
                    on_hobby_toggled, pattern=r"^onb_hobby(:[A-Za-z]+|_done)$"
                ),
                MessageHandler(filters.TEXT & ~filters.COMMAND, on_hobbies_typed),
            ],
            STATE_MIN_AGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, on_min_age_received)
            ],
            STATE_MAX_AGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, on_max_age_received)
            ],
            STATE_VIDEO: [
                MessageHandler(
                    filters.VIDEO | filters.VIDEO_NOTE, on_video_selfie_received
                ),
                MessageHandler(filters.PHOTO, on_photo_verification_received),
                MessageHandler(
                    filters.ALL & ~filters.COMMAND, on_invalid_video_during_onboarding
                ),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_onboarding)],
        allow_reentry=True,
    )
