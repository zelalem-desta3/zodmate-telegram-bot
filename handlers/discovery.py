"""Discovery, Manual Matchmaking Filters, Mutual Likes, Likes, and Blocked Users for Zodmate."""

from __future__ import annotations

import logging
from typing import Any, Dict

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
from handlers.messaging import build_contact_action_rows
from i18n import PURPOSE_CODES, format_purposes, t
from utils.activity import format_activity_status

logger = logging.getLogger("zodmate.discovery")

MANUAL_FILTER_INPUT_STATE = 720


def _discovery_card_keyboard(lang: str, target_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(lang, "btn_like"), callback_data=f"disc:like:{target_id}"
                ),
                InlineKeyboardButton(
                    t(lang, "btn_dislike"), callback_data=f"disc:dislike:{target_id}"
                ),
                InlineKeyboardButton(
                    t(lang, "btn_pass"), callback_data=f"disc:pass:{target_id}"
                ),
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_msg_request"),
                    callback_data=f"req:compose:{target_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_why_match"),
                    callback_data=f"disc:explain:{target_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_block"), callback_data=f"disc:block:{target_id}"
                ),
                InlineKeyboardButton(
                    t(lang, "btn_report"), callback_data=f"disc:report:{target_id}"
                ),
            ],
            [
                InlineKeyboardButton(
                    t(lang, "btn_back_menu"), callback_data="menu:home"
                )
            ],
        ]
    )


async def _send_profile_card(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    lang: str,
    candidate: Dict[str, Any],
) -> None:
    verified_label = (
        t(lang, "verified_yes")
        if candidate["verification_status"] == "approved"
        else t(lang, "verified_no")
    )
    vip_tag = (
        " · VIP"
        if candidate.get("is_vip_active") and candidate.get("vip_badge_enabled", 1)
        else ""
    )
    caption = t(
        lang,
        "profile_card",
        name=candidate["display_name"] or "Member",
        age=candidate["age"],
        vip_tag=vip_tag,
        city=candidate["city"] or "-",
        verified_label=verified_label,
        activity_label=format_activity_status(lang, candidate.get("last_active_at")),
        purposes=format_purposes(lang, candidate.get("purposes") or []),
        interests=", ".join(candidate.get("interests") or []) or "-",
        bio=candidate["bio"] or "",
    )
    markup = _discovery_card_keyboard(lang, candidate["id"])
    if candidate.get("photo_file_id"):
        await context.bot.send_photo(
            chat_id=chat_id,
            photo=candidate["photo_file_id"],
            caption=caption,
            reply_markup=markup,
            parse_mode=ParseMode.HTML,
        )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=caption,
            reply_markup=markup,
            parse_mode=ParseMode.HTML,
        )


async def show_next_profile(
    update: Update, context: ContextTypes.DEFAULT_TYPE, answered: bool = False
) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return
    db.touch_user_activity(tg_user.id, tg_user.username)
    viewer = db.get_user_by_tg_id(tg_user.id)
    if not viewer:
        return
    lang = viewer.get("language", "en")

    require_verified = (
        db.get_platform_settings().get("require_verified_for_discovery", "1") == "1"
    )
    if not viewer["registration_complete"] or (
        require_verified and viewer["verification_status"] != "approved"
    ):
        ver_status = verification_label(lang, viewer.get("verification_status", "unsubmitted"))
        locked_text = t(lang, "discovery_locked", ver_status=ver_status)
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
        )
        if update.callback_query:
            await update.callback_query.answer()
            await safe_edit_message_text(
                update.callback_query,
                locked_text,
                context=context,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        elif update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=locked_text,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        return

    candidate = db.get_next_discovery_candidate(viewer["id"])
    if not candidate:
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
        )
        text = t(lang, "discovery_empty")
        if update.callback_query:
            if not answered:
                await update.callback_query.answer()
            try:
                await safe_edit_message_text(
                    update.callback_query,
                    text,
                    context=context,
                    reply_markup=kb,
                    parse_mode=ParseMode.HTML,
                )
                return
            except Exception:
                pass
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=text,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        return

    if update.callback_query and not answered:
        await update.callback_query.answer()
    if update.effective_chat:
        await _send_profile_card(context, update.effective_chat.id, lang, candidate)


# ---------------- Manual Matchmaking ----------------


async def show_manual_match_menu(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return
    db.touch_user_activity(tg_user.id, tg_user.username)
    viewer = db.get_user_by_tg_id(tg_user.id)
    if not viewer:
        return
    lang = viewer.get("language", "en")

    require_verified = (
        db.get_platform_settings().get("require_verified_for_discovery", "1") == "1"
    )
    if not viewer["registration_complete"] or (
        require_verified and viewer["verification_status"] != "approved"
    ):
        ver_status = verification_label(lang, viewer.get("verification_status", "unsubmitted"))
        if update.callback_query:
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(
                t(lang, "discovery_locked", ver_status=ver_status),
                parse_mode=ParseMode.HTML,
            )
        return

    filters_dict = context.user_data.setdefault("manual_filters", {})
    summary_parts = []
    if filters_dict.get("city"):
        summary_parts.append(f"City={filters_dict['city']}")
    if filters_dict.get("purpose"):
        summary_parts.append(f"Purpose={filters_dict['purpose']}")
    if filters_dict.get("interest"):
        summary_parts.append(f"Interest={filters_dict['interest']}")
    if filters_dict.get("recent_days"):
        summary_parts.append(f"Active<={filters_dict['recent_days']}d")
    if filters_dict.get("vip_only"):
        summary_parts.append("VIP Only")
    summary = ", ".join(summary_parts) if summary_parts else "Reciprocal Defaults"

    kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Filter by City", callback_data="mm:set:city"),
                InlineKeyboardButton("Filter by Interest", callback_data="mm:set:interest"),
            ],
            [
                InlineKeyboardButton("Purpose: Serious", callback_data="mm:purpose:serious_relationship"),
                InlineKeyboardButton("Purpose: Blind Date", callback_data="mm:purpose:blind_date"),
            ],
            [
                InlineKeyboardButton("Active 24h", callback_data="mm:active:1"),
                InlineKeyboardButton("VIP Priority Filter", callback_data="mm:vip_toggle"),
            ],
            [
                InlineKeyboardButton("Search Matching Profiles", callback_data="mm:run"),
                InlineKeyboardButton("Reset Filters", callback_data="mm:reset"),
            ],
            [InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")],
        ]
    )
    text = t(lang, "manual_match_menu", filters=summary)
    if update.callback_query:
        await update.callback_query.answer()
        await safe_edit_message_text(
            update.callback_query,
            text,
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


async def handle_manual_match_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return
    viewer = db.get_user_by_tg_id(update.effective_user.id)
    if not viewer:
        await query.answer()
        return
    lang = viewer.get("language", "en")
    f = context.user_data.setdefault("manual_filters", {})
    parts = query.data.split(":")

    if parts[1] == "purpose" and len(parts) == 3 and parts[2] in PURPOSE_CODES:
        f["purpose"] = parts[2]
        await query.answer(f"Filter set: {parts[2]}")
        await show_manual_match_menu(update, context)
        return
    if parts[1] == "active" and len(parts) == 3:
        f["recent_days"] = int(parts[2])
        await query.answer("Filtered to active in last 24h")
        await show_manual_match_menu(update, context)
        return
    if parts[1] == "vip_toggle":
        f["vip_only"] = not f.get("vip_only", False)
        await query.answer("Toggled VIP filter")
        await show_manual_match_menu(update, context)
        return
    if parts[1] == "reset":
        context.user_data["manual_filters"] = {}
        await query.answer("Filters cleared")
        await show_manual_match_menu(update, context)
        return
    if parts[1] == "run":
        await query.answer()
        results = db.search_manual_candidates(
            viewer_id=viewer["id"],
            city=f.get("city"),
            purpose=f.get("purpose"),
            interest=f.get("interest"),
            recent_days=f.get("recent_days"),
            vip_only=bool(f.get("vip_only")),
            limit=3,
        )
        if not results:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id, text=t(lang, "discovery_empty")
                )
            return
        if update.effective_chat:
            for cand in results:
                await _send_profile_card(context, update.effective_chat.id, lang, cand)


async def start_manual_text_filter(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await query.answer()
    field = query.data.split(":")[2]
    context.user_data["mm_filter_field"] = field
    await query.edit_message_text(f"Type the {field} to filter by (or /cancel):")
    return MANUAL_FILTER_INPUT_STATE


async def save_manual_text_filter(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    msg = update.message
    field = context.user_data.pop("mm_filter_field", None)
    if msg and msg.text and field:
        f = context.user_data.setdefault("manual_filters", {})
        f[field] = msg.text.strip()[:50]
    await show_manual_match_menu(update, context)
    return ConversationHandler.END


async def cancel_manual_filter(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    context.user_data.pop("mm_filter_field", None)
    if update.effective_user:
        await send_main_menu(update, context, db, update.effective_user.id)
    return ConversationHandler.END


# ---------------- Likes, Mutual Likes & Blocked Users ----------------


async def show_likes_view(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return
    viewer = db.get_user_by_tg_id(tg_user.id)
    if not viewer:
        return
    lang = viewer.get("language", "en")
    if update.callback_query:
        await update.callback_query.answer()
    likes = db.get_outgoing_likes(viewer["id"])
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
    )
    if not likes:
        text = t(lang, "likes_empty")
    else:
        lines = [f"• <b>{u['display_name']}, {u['age']}</b> ({u['city']})" for u in likes[:15]]
        text = t(lang, "likes_header") + "\n\n" + "\n".join(lines)
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=text,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )


async def show_mutual_likes_view(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return
    viewer = db.get_user_by_tg_id(tg_user.id)
    if not viewer:
        return
    lang = viewer.get("language", "en")
    if update.callback_query:
        await update.callback_query.answer()
    mutuals = db.get_mutual_likes(viewer["id"])
    if not mutuals:
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
        )
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=t(lang, "mutual_likes_empty"),
                reply_markup=kb,
            )
        return

    rows = []
    for m in mutuals[:10]:
        if m.get("match_id"):
            rows.append(
                [
                    InlineKeyboardButton(
                        f"Chat: {m['display_name']}, {m['age']} ({m['city']})",
                        callback_data=f"chat:open:match:{m['match_id']}",
                    )
                ]
            )
    rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")])
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "mutual_likes_header"),
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )


async def show_blocked_users(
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
    viewer = db.get_user_by_tg_id(tg_user.id)
    if not viewer:
        return
    lang = viewer.get("language", "en")
    if update.callback_query:
        await update.callback_query.answer()

    blocked = db.get_blocked_users(viewer["id"])
    if not blocked:
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
        )
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=t(lang, "blocked_list_empty"),
                reply_markup=kb,
            )
        return

    rows = [
        [
            InlineKeyboardButton(
                f"Unblock {b['display_name']} ({b['age']})",
                callback_data=f"disc:unblock:{b['id']}",
            )
        ]
        for b in blocked
    ]
    rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")])
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "blocked_list_header"),
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )


async def handle_discovery_action(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return
    db.touch_user_activity(update.effective_user.id, update.effective_user.username)
    viewer = db.get_user_by_tg_id(update.effective_user.id)
    if not viewer:
        return
    lang = viewer.get("language", "en")

    parts = query.data.split(":")
    if len(parts) != 3 or not parts[2].isdigit():
        await query.answer()
        return
    action, target_id = parts[1], int(parts[2])
    target = db.get_user_by_id(target_id)

    if action == "explain":
        explanation = db.get_match_explanation(viewer["id"], target_id)
        if not explanation:
            await query.answer()
            return
        reasons = explanation.get("positive_factors") or []
        differences = explanation.get("potential_differences") or []
        reason_lines = reasons[:2] + [f"⚠ {d}" for d in differences[:1]]
        text = t(
            lang,
            "why_match_header",
            score=explanation.get("compatibility_score", 0),
            confidence=int(round((explanation.get("confidence") or 0) * 100)),
            reasons="\n".join(f"• {r}" for r in reason_lines) or explanation.get(
                "recommendation_reason", ""
            ),
        )
        await query.answer(text[:200], show_alert=True)
        return

    if action == "unblock":
        db.remove_block(viewer["id"], target_id)
        await query.answer("User unblocked")
        await show_blocked_users(update, context)
        return

    if action in ("like", "dislike", "pass"):
        is_match, match_id = db.record_swipe(viewer["id"], target_id, action)
        feedback_key = {
            "like": "liked_recorded",
            "dislike": "disliked_recorded",
            "pass": "passed_recorded",
        }[action]
        await query.answer(t(lang, feedback_key))
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass

        if is_match and match_id and target:
            viewer_rows = [
                [
                    InlineKeyboardButton(
                        t(lang, "btn_open_chat"),
                        callback_data=f"chat:open:match:{match_id}",
                    )
                ],
                *build_contact_action_rows(db, lang, viewer["id"], "match", match_id),
            ]
            viewer_kb = InlineKeyboardMarkup(viewer_rows)
            await context.bot.send_message(
                chat_id=viewer["telegram_id"],
                text=t(
                    lang,
                    "mutual_match_notify",
                    peer_name=target["display_name"] or "Member",
                    peer_age=target["age"],
                    peer_city=target["city"] or "",
                ),
                reply_markup=viewer_kb,
                parse_mode=ParseMode.HTML,
            )

            peer_lang = target.get("language", "en")
            peer_rows = [
                [
                    InlineKeyboardButton(
                        t(peer_lang, "btn_open_chat"),
                        callback_data=f"chat:open:match:{match_id}",
                    )
                ],
                *build_contact_action_rows(db, peer_lang, target["id"], "match", match_id),
            ]
            peer_kb = InlineKeyboardMarkup(peer_rows)
            try:
                await context.bot.send_message(
                    chat_id=target["telegram_id"],
                    text=t(
                        peer_lang,
                        "mutual_match_notify",
                        peer_name=viewer["display_name"] or "Member",
                        peer_age=viewer["age"],
                        peer_city=viewer["city"] or "",
                    ),
                    reply_markup=peer_kb,
                    parse_mode=ParseMode.HTML,
                )
            except Exception as exc:
                logger.warning("Could not notify match peer %s: %s", target_id, exc)

        await show_next_profile(update, context, answered=True)
        return

    if action == "block":
        db.create_block(viewer["id"], target_id)
        await query.answer(t(lang, "blocked_confirmed"), show_alert=True)
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass
        await show_next_profile(update, context, answered=True)
        return


def build_manual_filter_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_manual_text_filter, pattern=r"^mm:set:(city|interest)$")
        ],
        states={
            MANUAL_FILTER_INPUT_STATE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_manual_text_filter)
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel_manual_filter)],
        allow_reentry=True,
    )
