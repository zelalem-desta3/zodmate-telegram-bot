"""Shared UI keyboards, Layer A profile view, Ban Gate, and Main Menu renderer for Zodmate."""

from __future__ import annotations

from typing import Any, Dict

from telegram import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from config import settings
from database import Database
from i18n import format_purposes, t
from utils.activity import format_activity_status


def verification_label(lang: str, status: str) -> str:
    return t(lang, f"status_{status}")


async def safe_edit_message_text(
    query: CallbackQuery,
    text: str,
    context: ContextTypes.DEFAULT_TYPE | None = None,
    **kwargs: Any,
) -> None:
    try:
        await query.edit_message_text(text=text, **kwargs)
    except BadRequest as exc:
        msg = str(exc).lower()
        if "message is not modified" in msg:
            return
        if ("there is no text in the message" in msg or "message can't be edited" in msg) and context and query.message:
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=text,
                **kwargs,
            )
            return
        raise


async def safe_edit_reply_markup(
    query: CallbackQuery,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    try:
        await query.edit_message_reply_markup(reply_markup=reply_markup)
    except BadRequest as exc:
        if "message is not modified" in str(exc).lower():
            return
        raise


def vip_tier_label(user: Dict[str, Any]) -> str:
    if not user.get("is_vip_active"):
        return "Free"
    return f"VIP ({user.get('vip_tier', 'monthly').title()})"


async def reject_if_banned_or_restricted(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    db: Database,
    telegram_id: int,
    allow_restricted: bool = False,
) -> bool:
    """Returns True if the user was blocked due to permanent ban (or restriction if disallowed)."""
    user = db.get_user_by_tg_id(telegram_id)
    ban_rec = db.is_telegram_id_banned(
        telegram_id,
        update.effective_user.username if update.effective_user else None,
    )
    lang = (user or {}).get("language", "en")

    if (user and user.get("is_permanently_banned")) or ban_rec:
        reason = (
            (user or {}).get("ban_reason")
            or (ban_rec or {}).get("reason")
            or "Platform safety violation"
        )
        msg = t(lang, "banned_notice", reason=reason)
        if update.callback_query:
            await update.callback_query.answer("Account permanently banned.", show_alert=True)
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=msg, parse_mode=ParseMode.HTML
            )
        return True

    if not allow_restricted and user and (
        user.get("is_suspended") or user.get("under_safety_restriction")
    ):
        reason = (
            user.get("restriction_reason")
            or user.get("suspension_reason")
            or "Pending safety review"
        )
        msg = t(lang, "suspended_notice", reason=reason)
        if update.callback_query:
            await update.callback_query.answer("Account under safety review.", show_alert=True)
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=msg, parse_mode=ParseMode.HTML
            )
        return True

    return False


def build_main_menu_keyboard(user: Dict[str, Any]) -> InlineKeyboardMarkup:
    lang = user.get("language", "en")
    buttons = []
    if settings.mini_app_url.startswith("https://"):
        buttons.append(
            [
                InlineKeyboardButton(
                    t(lang, "btn_open_mini_app"),
                    web_app=WebAppInfo(url=settings.mini_app_url),
                )
            ]
        )
    buttons.extend(
        [
            [
                InlineKeyboardButton(t(lang, "menu_ai"), callback_data="menu:ai"),
                InlineKeyboardButton(t(lang, "menu_discover"), callback_data="menu:discover"),
            ],
        [
            InlineKeyboardButton(t(lang, "menu_manual_match"), callback_data="menu:manual_match"),
            InlineKeyboardButton(t(lang, "menu_my_profile"), callback_data="menu:my_profile"),
        ],
        [
            InlineKeyboardButton(t(lang, "menu_likes"), callback_data="menu:likes"),
            InlineKeyboardButton(t(lang, "menu_mutual_likes"), callback_data="menu:mutual_likes"),
        ],
        [
            InlineKeyboardButton(t(lang, "menu_matches"), callback_data="menu:matches"),
            InlineKeyboardButton(t(lang, "menu_requests"), callback_data="menu:requests"),
        ],
        [
            InlineKeyboardButton(t(lang, "menu_private_messages"), callback_data="menu:matches"),
            InlineKeyboardButton(t(lang, "menu_contact_admin"), callback_data="menu:contact_admin"),
        ],
        [
            InlineKeyboardButton(t(lang, "menu_vip"), callback_data="menu:vip"),
            InlineKeyboardButton(t(lang, "menu_subscription"), callback_data="menu:subscription"),
        ],
        [
            InlineKeyboardButton(t(lang, "menu_settings"), callback_data="menu:settings"),
            InlineKeyboardButton(t(lang, "menu_help"), callback_data="menu:help"),
        ],
        [
            InlineKeyboardButton(t(lang, "menu_blocked"), callback_data="menu:blocked"),
            InlineKeyboardButton(t(lang, "menu_report_user"), callback_data="menu:report_user"),
        ],
        [
            InlineKeyboardButton(t(lang, "menu_emergency_safety"), callback_data="safety_user:menu"),
        ],
        ]
    )
    if user.get("verification_status") in ("rejected", "unsubmitted"):
        buttons.append(
            [InlineKeyboardButton(t(lang, "menu_verify"), callback_data="menu:verify")]
        )
    return InlineKeyboardMarkup(buttons)


async def send_main_menu(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    db: Database,
    telegram_id: int,
) -> None:
    if await reject_if_banned_or_restricted(
        update, context, db, telegram_id, allow_restricted=True
    ):
        return
    user = db.get_user_by_tg_id(telegram_id)
    if not user:
        return
    lang = user.get("language", "en")
    ver_status = verification_label(lang, user.get("verification_status", "unsubmitted"))
    text = t(
        lang,
        "main_menu",
        ver_status=ver_status,
        vip_label=vip_tier_label(user),
    )
    if user.get("under_safety_restriction") or user.get("is_suspended"):
        reason = user.get("restriction_reason") or user.get("suspension_reason") or "Safety review"
        text += f"\n\n<i>Safety Notice: Discovery and messaging are temporarily restricted ({reason}).</i>"

    markup = build_main_menu_keyboard(user)

    if update.callback_query:
        try:
            await safe_edit_message_text(
                update.callback_query,
                text=text,
                context=context,
                reply_markup=markup,
                parse_mode=ParseMode.HTML,
            )
            return
        except Exception:
            pass
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=text,
            reply_markup=markup,
            parse_mode=ParseMode.HTML,
        )


async def show_my_public_profile(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(
        update, context, db, tg_user.id, allow_restricted=True
    ):
        return
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return
    pub = db.get_public_profile(user["id"])
    if not pub:
        return
    lang = user.get("language", "en")
    vip_tag = " · VIP" if pub.get("vip_badge_visible") else ""
    verified_label = (
        t(lang, "verified_yes")
        if pub["verification_status"] == "approved"
        else t(lang, "verified_no")
    )
    caption = t(
        lang,
        "profile_card",
        name=pub["display_name"] or "Member",
        age=pub["age"] or 18,
        vip_tag=vip_tag,
        city=pub["city"] or "-",
        verified_label=verified_label,
        activity_label=format_activity_status(lang, pub["last_active_at"]),
        purposes=format_purposes(lang, pub["purposes"]),
        interests=", ".join(pub["interests"]) or "-",
        bio=pub["bio"] or "",
    )
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
    )
    if update.callback_query:
        await update.callback_query.answer()
    if update.effective_chat:
        if pub.get("photo_file_id"):
            await context.bot.send_photo(
                chat_id=update.effective_chat.id,
                photo=pub["photo_file_id"],
                caption=caption,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        else:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=caption,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
