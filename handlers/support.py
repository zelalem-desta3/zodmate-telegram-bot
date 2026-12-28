"""Private User-to-Administrator Communication & Consent-Based Introduction Handlers for Zodmate."""

from __future__ import annotations

import logging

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

from database import Database, utc_now_iso
from handlers.common import reject_if_banned_or_restricted, send_main_menu
from i18n import t

logger = logging.getLogger("zodmate.support")

STATE_CONTACT_ADMIN = 960


async def start_contact_admin(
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
    user = db.upsert_user_start(tg_user.id, telegram_username=tg_user.username)
    lang = user.get("language", "en")

    history = db.get_admin_conversation(user["id"], limit=8)
    history_text = ""
    if history:
        lines = []
        for item in history:
            who = "You" if item["sender_role"] == "user" else "Admin"
            lines.append(
                f"<i>[{item['created_at']}]</i> <b>{who}:</b> {item['message_text']}"
            )
        history_text = "\n\n<b>Conversation History:</b>\n" + "\n".join(lines)

    if update.callback_query:
        await update.callback_query.answer()
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="support:exit")]]
    )
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "contact_admin_intro") + history_text,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )
    return STATE_CONTACT_ADMIN


async def receive_user_message_to_admin(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg or not msg.text:
        return STATE_CONTACT_ADMIN
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")
    text = msg.text.strip()[:1500]
    db.create_admin_message(
        user_id=user["id"],
        sender_role="user",
        sender_tg_id=tg_user.id,
        message_text=text,
    )

    admin_notice = (
        f"<b>New Support Message from User #{user['id']}</b>\n"
        f"Account: {user.get('display_name') or 'Unfinished'} · TG ID: <code>{tg_user.id}</code>"
        + (f" (@{tg_user.username})" if tg_user.username else "")
        + f"\n\n{text}\n\nReply via /admin or <code>/reply_user {user['id']} &lt;message&gt;</code>"
    )
    for adm_tg_id in db.get_admin_tg_ids_with_capability("support"):
        try:
            await context.bot.send_message(
                chat_id=adm_tg_id, text=admin_notice, parse_mode=ParseMode.HTML
            )
        except Exception:
            pass

    await msg.reply_text(
        t(lang, "contact_admin_sent", timestamp=utc_now_iso()),
        parse_mode=ParseMode.HTML,
    )
    return STATE_CONTACT_ADMIN


async def exit_contact_admin(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    if update.callback_query:
        await update.callback_query.answer()
    if update.effective_user:
        await send_main_menu(update, context, db, update.effective_user.id)
    return ConversationHandler.END


async def handle_intro_consent_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        await query.answer()
        return
    lang = user.get("language", "en")
    _, action, rec_str = query.data.split(":")
    rec_id = int(rec_str)
    accept = action == "accept"

    updated = db.respond_recommendation_consent(rec_id, user["id"], accept=accept)
    if not updated:
        await query.answer("Introduction no longer available.", show_alert=True)
        return

    await query.answer()
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except Exception:
        pass

    peer_id = (
        updated["user_b_id"]
        if updated["user_a_id"] == user["id"]
        else updated["user_a_id"]
    )
    peer = db.get_user_by_id(peer_id)

    if not accept:
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=t(lang, "intro_declined")
            )
        return

    if updated["resulting_match_id"] and peer:
        match_id = updated["resulting_match_id"]
        for member, other in ((user, peer), (peer, user)):
            m_lang = member.get("language", "en")
            kb = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            t(m_lang, "btn_open_chat"),
                            callback_data=f"chat:open:match:{match_id}",
                        )
                    ]
                ]
            )
            try:
                await context.bot.send_message(
                    chat_id=member["telegram_id"],
                    text=t(
                        m_lang,
                        "intro_both_accepted",
                        peer_name=other.get("display_name") or "Member",
                    ),
                    reply_markup=kb,
                    parse_mode=ParseMode.HTML,
                )
            except Exception as exc:
                logger.warning("Failed sending confirmed intro chat prompt: %s", exc)
    elif peer and update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(
                lang,
                "intro_accepted_wait",
                peer_name=peer.get("display_name") or "Member",
            ),
        )


def build_contact_admin_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("contact_admin", start_contact_admin),
            CallbackQueryHandler(start_contact_admin, pattern=r"^menu:contact_admin$"),
        ],
        states={
            STATE_CONTACT_ADMIN: [
                CallbackQueryHandler(exit_contact_admin, pattern=r"^support:exit$"),
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND, receive_user_message_to_admin
                ),
            ]
        },
        fallbacks=[
            CommandHandler("menu", exit_contact_admin),
            CommandHandler("cancel", exit_contact_admin),
        ],
        allow_reentry=True,
    )
