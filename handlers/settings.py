"""Profile settings, language switch, interests, VIP badge toggle, hide profile, and account deletion for Zodmate."""

from __future__ import annotations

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
    safe_edit_message_text,
    send_main_menu,
    verification_label,
)
from i18n import LANGUAGE_NAMES, PURPOSE_CODES, SUPPORTED_LANGUAGES, language_label, t

STATE_EDIT_BIO = 510
STATE_EDIT_MIN_AGE = 511
STATE_EDIT_MAX_AGE = 512
STATE_EDIT_PURPOSES = 513
STATE_EDIT_INTERESTS = 514
STATE_EDIT_PHOTO = 515


def _settings_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(lang, "btn_switch_lang"), callback_data="settings:lang"
                )
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_edit_age_range"), callback_data="settings:edit_age"
                ),
                InlineKeyboardButton(
                    t(lang, "btn_edit_bio"), callback_data="settings:edit_bio"
                ),
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_edit_purposes"), callback_data="settings:edit_purposes"
                ),
                InlineKeyboardButton(
                    t(lang, "btn_edit_interests"), callback_data="settings:edit_interests"
                ),
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_toggle_vip_badge"), callback_data="settings:vip_badge"
                ),
                InlineKeyboardButton(
                    t(lang, "btn_toggle_hide_profile"), callback_data="settings:hide_profile"
                ),
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_edit_photo"), callback_data="settings:edit_photo"
                ),
                InlineKeyboardButton(
                    t(lang, "btn_remove_photo"), callback_data="settings:remove_photo"
                ),
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_delete_account"), callback_data="settings:delete_ask"
                ),
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_back_menu"), callback_data="menu:home"
                )
            ],
        ]
    )


async def show_settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(
        update, context, db, tg_user.id, allow_restricted=True
    ):
        return
    db.touch_user_activity(tg_user.id)
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return
    lang = user.get("language", "en")
    text = t(
        lang,
        "settings_menu",
        name=user.get("display_name") or "-",
        age=user.get("age") or "-",
        city=user.get("city") or "-",
        min_age=user.get("min_pref_age", 18),
        max_age=user.get("max_pref_age", 45),
        lang=language_label(lang),
        vip_badge="Yes" if user.get("vip_badge_enabled") else "Hidden",
        hidden="Yes" if user.get("user_hidden_profile") else "No",
        ver_status=verification_label(lang, user.get("verification_status", "unsubmitted")),
    )
    kb = _settings_keyboard(lang)
    if update.callback_query:
        await update.callback_query.answer()
        await safe_edit_message_text(
            update.callback_query,
            text=text,
            context=context,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )
    elif update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=text,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )


async def handle_settings_action(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        await query.answer()
        return
    lang = user.get("language", "en")
    action = query.data.split(":", 1)[1]

    if action == "lang":
        await query.answer()
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("English", callback_data="settings:setlang:en"),
                    InlineKeyboardButton("አማርኛ", callback_data="settings:setlang:am"),
                ],
                [
                    InlineKeyboardButton("Español", callback_data="settings:setlang:es"),
                    InlineKeyboardButton("العربية", callback_data="settings:setlang:ar"),
                ],
                [
                    InlineKeyboardButton("中文", callback_data="settings:setlang:zh"),
                    InlineKeyboardButton("Français", callback_data="settings:setlang:fr"),
                ],
                [
                    InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:settings"),
                ],
            ]
        )
        await safe_edit_message_text(
            query,
            t(lang, "choose_language"),
            context=context,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )
        return

    if action.startswith("setlang:"):
        new_lang = action.split(":", 1)[1]
        if new_lang in SUPPORTED_LANGUAGES:
            db.update_user_fields(update.effective_user.id, language=new_lang)
        await query.answer(f"Language: {LANGUAGE_NAMES.get(new_lang, 'English')}")
        await show_settings(update, context)
        return

    if action == "vip_badge":
        new_val = 0 if user.get("vip_badge_enabled", 1) else 1
        db.update_user_fields(update.effective_user.id, vip_badge_enabled=new_val)
        await query.answer("VIP badge preference updated")
        await show_settings(update, context)
        return

    if action == "hide_profile":
        hidden = db.toggle_hidden_profile(update.effective_user.id)
        await query.answer(
            "Profile hidden from discovery" if hidden else "Profile visible in discovery"
        )
        await show_settings(update, context)
        return

    if action == "remove_photo":
        db.update_user_fields(
            update.effective_user.id,
            photo_file_id=None,
            profile_photos=[],
        )
        await query.answer(t(lang, "photo_removed"), show_alert=True)
        await show_settings(update, context)
        return

    if action == "delete_ask":
        await query.answer()
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        t(lang, "btn_confirm_delete"),
                        callback_data="settings:delete_confirm",
                    )
                ],
                [
                    InlineKeyboardButton(
                        t(lang, "btn_cancel_delete"), callback_data="menu:settings"
                    )
                ],
            ]
        )
        await query.edit_message_text(
            t(lang, "confirm_delete"), reply_markup=kb, parse_mode=ParseMode.HTML
        )
        return

    if action == "delete_confirm":
        await query.answer()
        ok = db.delete_user_account(update.effective_user.id)
        await query.edit_message_text(
            t(lang, "account_deleted")
            if ok
            else "Account deletion is unavailable during an active ban."
        )
        return


async def start_edit_bio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    await query.edit_message_text(t(lang, "ask_bio"), parse_mode=ParseMode.HTML)
    return STATE_EDIT_BIO


async def save_edited_bio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg or not msg.text:
        return STATE_EDIT_BIO
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")
    bio = msg.text.strip()
    if not (10 <= len(bio) <= 300):
        await msg.reply_text(t(lang, "invalid_bio"))
        return STATE_EDIT_BIO
    db.update_user_fields(tg_user.id, bio=bio)
    await show_settings(update, context)
    return ConversationHandler.END


async def start_edit_interests(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query:
        return ConversationHandler.END
    await query.answer()
    await query.edit_message_text(
        "Send your comma-separated interests (e.g. Coffee, Architecture, Music, Hiking):"
    )
    return STATE_EDIT_INTERESTS


async def save_edited_interests(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg or not msg.text:
        return STATE_EDIT_INTERESTS
    items = [p.strip()[:30] for p in msg.text.split(",") if p.strip()][:10]
    db.update_user_fields(tg_user.id, interests=items)
    await show_settings(update, context)
    return ConversationHandler.END


async def start_edit_age(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    await query.edit_message_text(t(lang, "ask_min_age"), parse_mode=ParseMode.HTML)
    return STATE_EDIT_MIN_AGE


async def save_edit_min_age(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg or not msg.text:
        return STATE_EDIT_MIN_AGE
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")
    val = msg.text.strip()
    if not val.isdigit() or not (18 <= int(val) <= 99):
        await msg.reply_text(t(lang, "invalid_age_range", min_val=18, max_val=99))
        return STATE_EDIT_MIN_AGE
    context.user_data["edit_min_age"] = int(val)
    await msg.reply_text(t(lang, "ask_max_age", min_age=int(val)), parse_mode=ParseMode.HTML)
    return STATE_EDIT_MAX_AGE


async def save_edit_max_age(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg or not msg.text:
        return STATE_EDIT_MAX_AGE
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")
    min_age = int(context.user_data.get("edit_min_age", 18))
    val = msg.text.strip()
    if not val.isdigit() or not (min_age <= int(val) <= 99):
        await msg.reply_text(t(lang, "invalid_age_range", min_val=min_age, max_val=99))
        return STATE_EDIT_MAX_AGE
    db.update_user_fields(tg_user.id, min_pref_age=min_age, max_pref_age=int(val))
    await show_settings(update, context)
    return ConversationHandler.END


def _edit_purposes_kb(lang: str, selected: List[str]) -> InlineKeyboardMarkup:
    rows = []
    for code in PURPOSE_CODES:
        prefix = "✅ " if code in selected else "⬜ "
        rows.append(
            [
                InlineKeyboardButton(
                    prefix + t(lang, f"purpose_{code}"),
                    callback_data=f"editp:{code}",
                )
            ]
        )
    rows.append(
        [InlineKeyboardButton(t(lang, "btn_confirm_purposes"), callback_data="editp_done")]
    )
    return InlineKeyboardMarkup(rows)


async def start_edit_purposes(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")
    selected = list(user.get("purposes") or [])
    context.user_data["edit_purposes"] = selected
    await query.edit_message_text(
        t(lang, "ask_purposes"),
        reply_markup=_edit_purposes_kb(lang, selected),
        parse_mode=ParseMode.HTML,
    )
    return STATE_EDIT_PURPOSES


async def toggle_edit_purposes(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    selected: List[str] = list(context.user_data.get("edit_purposes") or [])

    if query.data == "editp_done":
        if not selected:
            await query.answer(t(lang, "purpose_need_one"), show_alert=True)
            return STATE_EDIT_PURPOSES
        await query.answer()
        if user and user.get("under_safety_restriction") and "sex_only" in selected:
            selected = [s for s in selected if s != "sex_only"]
            if not selected:
                selected = ["online_talking_friend"]
        db.update_user_fields(update.effective_user.id, purposes=selected)
        await show_settings(update, context)
        return ConversationHandler.END

    await query.answer()
    code = query.data.split(":", 1)[1]
    if code in selected:
        selected.remove(code)
    else:
        selected.append(code)
    context.user_data["edit_purposes"] = selected
    await query.edit_message_reply_markup(
        reply_markup=_edit_purposes_kb(lang, selected)
    )
    return STATE_EDIT_PURPOSES


async def start_edit_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    await safe_edit_message_text(
        query,
        t(lang, "ask_edit_photo"),
        context=context,
        parse_mode=ParseMode.HTML,
    )
    return STATE_EDIT_PHOTO


async def save_edited_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg or not msg.photo:
        return STATE_EDIT_PHOTO
    user = db.get_user_by_tg_id(tg_user.id)
    lang = (user or {}).get("language", "en")
    file_id = msg.photo[-1].file_id
    existing_photos = list((user or {}).get("profile_photos") or [])
    updated_gallery = [{"file_id": file_id, "is_primary": True, "source": "telegram"}]
    for item in existing_photos:
        if isinstance(item, dict) and item.get("file_id") != file_id:
            updated_gallery.append({**item, "is_primary": False})
    db.update_user_fields(
        tg_user.id,
        photo_file_id=file_id,
        profile_photos=updated_gallery[:6],
    )
    await msg.reply_text(t(lang, "photo_updated"))
    await show_settings(update, context)
    return ConversationHandler.END


async def cancel_settings_edit(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if tg_user:
        await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


def build_settings_edit_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_edit_bio, pattern=r"^settings:edit_bio$"),
            CallbackQueryHandler(start_edit_age, pattern=r"^settings:edit_age$"),
            CallbackQueryHandler(start_edit_purposes, pattern=r"^settings:edit_purposes$"),
            CallbackQueryHandler(start_edit_interests, pattern=r"^settings:edit_interests$"),
            CallbackQueryHandler(start_edit_photo, pattern=r"^settings:edit_photo$"),
        ],
        states={
            STATE_EDIT_BIO: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_edited_bio)
            ],
            STATE_EDIT_INTERESTS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_edited_interests)
            ],
            STATE_EDIT_MIN_AGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_edit_min_age)
            ],
            STATE_EDIT_MAX_AGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_edit_max_age)
            ],
            STATE_EDIT_PURPOSES: [
                CallbackQueryHandler(
                    toggle_edit_purposes, pattern=r"^(editp:[a-z_]+|editp_done)$"
                )
            ],
            STATE_EDIT_PHOTO: [
                MessageHandler(filters.PHOTO, save_edited_photo)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_settings_edit)],
        allow_reentry=True,
    )
