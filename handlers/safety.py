"""User Safety Reporting (12 Categories + Multi-File Evidence), Emergency Safety Controls, and Ban Appeals for Zodmate."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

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

from database import Database
from handlers.common import reject_if_banned_or_restricted, send_main_menu
from i18n import REPORT_CATEGORIES, t

logger = logging.getLogger("zodmate.safety")

STATE_REP_TARGET = 730
STATE_REP_CATEGORY = 731
STATE_REP_REASON = 732
STATE_REP_EVIDENCE = 733
STATE_APPEAL_TEXT = 740


def _category_keyboard(lang: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                t(lang, f"rep_cat_{cat}"), callback_data=f"rep_cat:{cat}"
            )
        ]
        for cat in REPORT_CATEGORIES
    ]
    rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="rep_cancel")])
    return InlineKeyboardMarkup(rows)


def _evidence_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(lang, "btn_submit_report"), callback_data="rep_submit"
                )
            ],
            [InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="rep_cancel")],
        ]
    )


def _extract_evidence_item(message: Message) -> Dict[str, Any] | None:
    fwd_meta = None
    if message.forward_origin is not None:
        fwd_meta = str(message.forward_origin)

    if message.photo:
        return {
            "evidence_type": "photo",
            "file_id": message.photo[-1].file_id,
            "text_content": message.caption,
            "forwarded_meta": fwd_meta,
        }
    if message.video:
        return {
            "evidence_type": "video",
            "file_id": message.video.file_id,
            "text_content": message.caption,
            "forwarded_meta": fwd_meta,
        }
    if message.video_note:
        return {
            "evidence_type": "video_note",
            "file_id": message.video_note.file_id,
            "text_content": None,
            "forwarded_meta": fwd_meta,
        }
    if message.voice:
        return {
            "evidence_type": "voice",
            "file_id": message.voice.file_id,
            "text_content": message.caption,
            "forwarded_meta": fwd_meta,
        }
    if message.audio:
        return {
            "evidence_type": "audio",
            "file_id": message.audio.file_id,
            "text_content": message.caption,
            "forwarded_meta": fwd_meta,
        }
    if message.document:
        return {
            "evidence_type": "document",
            "file_id": message.document.file_id,
            "text_content": message.caption or message.document.file_name,
            "forwarded_meta": fwd_meta,
        }
    if message.text:
        return {
            "evidence_type": "forwarded_text" if fwd_meta else "text",
            "file_id": None,
            "text_content": message.text.strip()[:1500],
            "forwarded_meta": fwd_meta,
        }
    return None


async def start_report_flow(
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
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")

    target_id = None
    conv_ref = None
    if update.callback_query and update.callback_query.data:
        await update.callback_query.answer()
        data = update.callback_query.data
        if data.startswith("disc:report:"):
            target_id = int(data.split(":")[2])
        elif data.startswith("chat:report:"):
            parts = data.split(":")
            target_id = int(parts[2])
            conv_ref = parts[3] if len(parts) > 3 else None

    context.user_data["rep_draft"] = {
        "target_id": target_id,
        "conv_ref": conv_ref,
        "evidence": [],
    }

    if target_id is None:
        convs = db.get_active_conversations(user["id"])
        if convs:
            rows = [
                [
                    InlineKeyboardButton(
                        f"Report {c['peer_name']} ({c['peer_age']}, {c['peer_city']})",
                        callback_data=f"rep_pick:{c['peer_id']}:{c['conv_type']}-{c['ref_id']}",
                    )
                ]
                for c in convs[:8]
            ]
            rows.append(
                [
                    InlineKeyboardButton(
                        "Report Other Account by ID", callback_data="rep_pick_manual"
                    )
                ]
            )
            rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="rep_cancel")])
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="Select the member you wish to report safely:",
                    reply_markup=InlineKeyboardMarkup(rows),
                )
            return STATE_REP_TARGET

        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="Enter the member's internal User ID or display name to report (or /cancel):",
            )
        return STATE_REP_TARGET

    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "report_choose_category"),
            reply_markup=_category_keyboard(lang),
            parse_mode=ParseMode.HTML,
        )
    return STATE_REP_CATEGORY


async def pick_report_target_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    draft = context.user_data.setdefault("rep_draft", {"evidence": []})

    if query.data == "rep_pick_manual":
        await query.edit_message_text("Enter the member's internal User ID (or /cancel):")
        return STATE_REP_TARGET

    parts = query.data.split(":")
    draft["target_id"] = int(parts[1])
    draft["conv_ref"] = parts[2] if len(parts) > 2 else None
    await query.edit_message_text(
        t(lang, "report_choose_category"),
        reply_markup=_category_keyboard(lang),
        parse_mode=ParseMode.HTML,
    )
    return STATE_REP_CATEGORY


async def pick_report_target_text(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    msg = update.message
    if not msg or not msg.text or not update.effective_user:
        return STATE_REP_TARGET
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")
    raw = msg.text.strip()

    target = None
    if raw.isdigit():
        target = db.get_user_by_id(int(raw))
    else:
        matches = db.list_users_for_admin(search=raw, limit=1)
        if matches:
            target = matches[0]

    if not target or (user and target["id"] == user["id"]):
        await msg.reply_text("Member not found. Enter a valid internal User ID (or /cancel):")
        return STATE_REP_TARGET

    draft = context.user_data.setdefault("rep_draft", {"evidence": []})
    draft["target_id"] = target["id"]
    await msg.reply_text(
        t(lang, "report_choose_category"),
        reply_markup=_category_keyboard(lang),
        parse_mode=ParseMode.HTML,
    )
    return STATE_REP_CATEGORY


async def select_report_category(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    db: Database = context.bot_data["db"]
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        await query.answer()
        return ConversationHandler.END
    lang = user.get("language", "en")
    cat = query.data.split(":", 1)[1]
    draft = context.user_data.setdefault("rep_draft", {"evidence": []})
    target_id = draft.get("target_id")
    if not target_id:
        await query.answer("Missing target", show_alert=True)
        return ConversationHandler.END

    ok, err_code = db.check_report_eligibility(user["id"], int(target_id), cat)
    if not ok:
        await query.answer()
        msg_key = "report_rate_limited" if err_code == "rate_limited" else "report_duplicate"
        await query.edit_message_text(t(lang, msg_key))
        context.user_data.pop("rep_draft", None)
        return ConversationHandler.END

    draft["category"] = cat
    await query.answer()
    await query.edit_message_text(t(lang, "ask_report_reason"), parse_mode=ParseMode.HTML)
    return STATE_REP_REASON


async def receive_report_reason(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    msg = update.message
    if not msg or not msg.text or not update.effective_user:
        return STATE_REP_REASON
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")

    reason = msg.text.strip()
    if len(reason) < 10:
        await msg.reply_text("Please describe what happened in at least 10 characters (or /cancel).")
        return STATE_REP_REASON

    draft = context.user_data.setdefault("rep_draft", {"evidence": []})
    draft["reason"] = reason[:1000]
    await msg.reply_text(
        t(lang, "ask_report_evidence"),
        reply_markup=_evidence_keyboard(lang),
        parse_mode=ParseMode.HTML,
    )
    return STATE_REP_EVIDENCE


async def receive_report_evidence(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    msg = update.message
    if not msg or not update.effective_user:
        return STATE_REP_EVIDENCE
    user = db.get_user_by_tg_id(update.effective_user.id)
    lang = (user or {}).get("language", "en")

    item = _extract_evidence_item(msg)
    if not item:
        await msg.reply_text(
            "Unsupported attachment. Send a photo, video, voice/audio, document, or text, then tap Submit Report.",
            reply_markup=_evidence_keyboard(lang),
        )
        return STATE_REP_EVIDENCE

    draft = context.user_data.setdefault("rep_draft", {"evidence": []})
    ev_list: List[Dict[str, Any]] = draft.setdefault("evidence", [])
    if len(ev_list) >= 10:
        await msg.reply_text(
            "Maximum 10 evidence items reached. Tap Submit Report to send your report.",
            reply_markup=_evidence_keyboard(lang),
        )
        return STATE_REP_EVIDENCE

    ev_list.append(item)
    await msg.reply_text(
        t(lang, "evidence_added", count=len(ev_list)),
        reply_markup=_evidence_keyboard(lang),
    )
    return STATE_REP_EVIDENCE


async def finalize_safety_report(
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
    draft = context.user_data.pop("rep_draft", None)
    if not draft or not draft.get("target_id") or not draft.get("reason"):
        await query.edit_message_text(t(lang, "cancelled"))
        return ConversationHandler.END

    res = db.submit_safety_report(
        reporter_id=user["id"],
        reported_id=int(draft["target_id"]),
        category=draft.get("category", "other_safety"),
        reason=draft["reason"],
        evidence_items=draft.get("evidence") or [],
        conversation_ref=draft.get("conv_ref"),
        block_reported=True,
    )

    # Confidential alert to authorized safety admins ONLY — never forwards minor/sensitive media automatically
    safety_admins = db.get_admin_tg_ids_with_capability("safety")
    alert_text = (
        f"<b>[{res['severity'].upper()}] New Safety Report {res['report_ref']}</b>\n"
        f"Category: <code>{draft.get('category')}</code>\n"
        f"Reported User ID: <code>{draft['target_id']}</code> · Evidence items: <b>{res['evidence_count']}</b>\n"
        + ("<i>Urgent underage protection hold applied automatically.</i>\n" if res["is_underage_flag"] else "")
        + "Open /safety to inspect audited evidence and investigate."
    )
    for adm_tg in safety_admins:
        try:
            await context.bot.send_message(
                chat_id=adm_tg, text=alert_text, parse_mode=ParseMode.HTML
            )
        except Exception:
            pass

    await query.edit_message_text(
        t(
            lang,
            "report_submitted_ref",
            ref=res["report_ref"],
            severity=res["severity"].upper(),
            count=res["evidence_count"],
        ),
        parse_mode=ParseMode.HTML,
    )
    await send_main_menu(update, context, db, update.effective_user.id)
    return ConversationHandler.END


async def cancel_safety_report(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    context.user_data.pop("rep_draft", None)
    db: Database = context.bot_data["db"]
    if update.callback_query:
        await update.callback_query.answer()
    if update.effective_user:
        await send_main_menu(update, context, db, update.effective_user.id)
    return ConversationHandler.END


def build_report_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_report_flow, pattern=r"^disc:report:\d+$"),
            CallbackQueryHandler(start_report_flow, pattern=r"^chat:report:\d+:[a-z0-9-]+$"),
            CallbackQueryHandler(start_report_flow, pattern=r"^menu:report_user$"),
        ],
        states={
            STATE_REP_TARGET: [
                CallbackQueryHandler(
                    pick_report_target_callback,
                    pattern=r"^(rep_pick:\d+:[a-z0-9-]+|rep_pick_manual)$",
                ),
                MessageHandler(filters.TEXT & ~filters.COMMAND, pick_report_target_text),
            ],
            STATE_REP_CATEGORY: [
                CallbackQueryHandler(select_report_category, pattern=r"^rep_cat:[a-z_]+$")
            ],
            STATE_REP_REASON: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_report_reason)
            ],
            STATE_REP_EVIDENCE: [
                CallbackQueryHandler(finalize_safety_report, pattern=r"^rep_submit$"),
                MessageHandler(filters.ALL & ~filters.COMMAND, receive_report_evidence),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_safety_report, pattern=r"^rep_cancel$"),
            CommandHandler("cancel", cancel_safety_report),
        ],
        allow_reentry=True,
    )


# ---------------- Section 25H: Emergency Safety Controls ----------------


async def handle_emergency_safety_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(
        update, context, db, update.effective_user.id, allow_restricted=True
    ):
        return
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        await query.answer()
        return
    lang = user.get("language", "en")
    action = query.data.split(":", 1)[1]

    if action == "toggle_pause":
        paused = db.toggle_messaging_paused(update.effective_user.id)
        await query.answer(
            "Incoming messages paused" if paused else "Incoming messages resumed",
            show_alert=True,
        )
        user = db.get_user_by_tg_id(update.effective_user.id) or user
    elif action == "toggle_hide":
        hidden = db.toggle_hidden_profile(update.effective_user.id)
        await query.answer(
            "Profile hidden from discovery" if hidden else "Profile visible in discovery",
            show_alert=True,
        )
        user = db.get_user_by_tg_id(update.effective_user.id) or user
    elif action == "cancel_requests":
        cnt = db.cancel_all_pending_requests(user["id"])
        await query.answer(f"Cancelled {cnt} pending message request(s).", show_alert=True)
    else:
        await query.answer()

    paused_str = "YES (Paused)" if user.get("messaging_paused") else "No"
    hidden_str = "YES (Hidden)" if user.get("user_hidden_profile") else "No"
    kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "Pause / Resume Incoming Messages",
                    callback_data="safety_user:toggle_pause",
                )
            ],
            [
                InlineKeyboardButton(
                    "Hide / Show My Profile",
                    callback_data="safety_user:toggle_hide",
                )
            ],
            [
                InlineKeyboardButton(
                    "Cancel All Pending Message Requests",
                    callback_data="safety_user:cancel_requests",
                )
            ],
            [
                InlineKeyboardButton(
                    t(lang, "menu_report_user"),
                    callback_data="menu:report_user",
                )
            ],
            [InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")],
        ]
    )
    await query.edit_message_text(
        t(lang, "emergency_menu", paused=paused_str, hidden=hidden_str),
        reply_markup=kb,
        parse_mode=ParseMode.HTML,
    )


# ---------------- Section 25E: Ban Appeals (/appeal) ----------------


async def start_appeal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user or not update.message:
        return ConversationHandler.END
    user = db.get_user_by_tg_id(tg_user.id)
    if not user or not user.get("is_permanently_banned"):
        await update.message.reply_text("Your account does not have an active permanent ban.")
        return ConversationHandler.END
    await update.message.reply_text(
        "<b>Submit a Ban Appeal</b>\n"
        "Explain clearly why you believe this permanent ban should be reviewed (or /cancel).\n"
        "<i>Note: Submitting an appeal does not restore access unless a Super Administrator overturns the ban.</i>",
        parse_mode=ParseMode.HTML,
    )
    return STATE_APPEAL_TEXT


async def receive_appeal_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg or not msg.text:
        return ConversationHandler.END
    text = msg.text.strip()
    if len(text) < 15:
        await msg.reply_text("Please provide at least 15 characters explaining your appeal (or /cancel).")
        return STATE_APPEAL_TEXT

    ok, status, appeal_id = db.submit_appeal(tg_user.id, text)
    if ok:
        await msg.reply_text(
            f"Appeal <b>#{appeal_id}</b> submitted. A Super Administrator will review it privately.",
            parse_mode=ParseMode.HTML,
        )
    elif status == "already_pending":
        await msg.reply_text(f"You already have a pending appeal (#{appeal_id}) under review.")
    else:
        await msg.reply_text("Unable to submit appeal.")
    return ConversationHandler.END


async def cancel_appeal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message:
        await update.message.reply_text("Appeal cancelled.")
    return ConversationHandler.END


def build_appeal_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("appeal", start_appeal)],
        states={
            STATE_APPEAL_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_appeal_text)
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel_appeal)],
        allow_reentry=True,
    )
