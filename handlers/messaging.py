"""Private Messaging Relay (Method A: Mutual Matches, Method B: Pre-Match Message Requests).

All text, voice, and video messages are relayed strictly through Zodmate so neither
user's Telegram username, phone number, or Telegram account ID is ever exposed.
Every active conversation exposes a direct Report User and Leave Chat action.
"""

from __future__ import annotations

import logging
from typing import Optional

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
from i18n import format_purposes, t

logger = logging.getLogger("zodmate.messaging")

STATE_COMPOSE_REQUEST = 810
STATE_ACTIVE_CHAT = 820


def _extract_media(message: Message) -> tuple[Optional[str], Optional[str], Optional[str]]:
    if message.text:
        return "text", message.text.strip(), None
    if message.voice:
        return "voice", None, message.voice.file_id
    if message.video:
        return "video", message.caption, message.video.file_id
    if message.video_note:
        return "video_note", None, message.video_note.file_id
    return None, None, None


async def _send_relayed_payload(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    prefix_html: str,
    media_type: str,
    text_content: Optional[str],
    file_id: Optional[str],
    reply_markup: Optional[InlineKeyboardMarkup] = None,
) -> None:
    if media_type == "text" and text_content:
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"{prefix_html}{text_content}",
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
        )
    elif media_type == "voice" and file_id:
        await context.bot.send_voice(
            chat_id=chat_id,
            voice=file_id,
            caption=prefix_html.rstrip() if prefix_html else None,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
        )
    elif media_type == "video" and file_id:
        cap = f"{prefix_html}{text_content or ''}".strip()
        await context.bot.send_video(
            chat_id=chat_id,
            video=file_id,
            caption=cap or None,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
        )
    elif media_type == "video_note" and file_id:
        if prefix_html:
            await context.bot.send_message(
                chat_id=chat_id, text=prefix_html, parse_mode=ParseMode.HTML
            )
        await context.bot.send_video_note(
            chat_id=chat_id, video_note=file_id, reply_markup=reply_markup
        )


def build_contact_action_rows(
    db: Database,
    lang: str,
    viewer_user_id: int,
    conv_type: str,
    ref_id: int,
) -> list[list[InlineKeyboardButton]]:
    rows: list[list[InlineKeyboardButton]] = []
    mode = db.get_platform_settings().get("match_contact_mode", "consent")
    if mode == "relay_only":
        return rows
    contact = db.get_visible_peer_telegram_contact(viewer_user_id, conv_type, ref_id)
    if contact:
        rows.append(
            [
                InlineKeyboardButton(
                    t(lang, "btn_open_telegram_dm", handle=contact["handle"]),
                    url=contact["url"],
                )
            ]
        )
    if mode == "consent" and not db.has_shared_telegram_contact(
        viewer_user_id, conv_type, ref_id
    ):
        rows.append(
            [
                InlineKeyboardButton(
                    t(lang, "btn_share_tg_link"),
                    callback_data=f"chat:share_tg:{conv_type}:{ref_id}",
                )
            ]
        )
    return rows


# ---------------- Method B: Pre-Match Message Requests ----------------


async def start_message_request(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return ConversationHandler.END
    db.touch_user_activity(update.effective_user.id, update.effective_user.username)
    await query.answer()
    sender = db.get_user_by_tg_id(update.effective_user.id)
    if not sender:
        return ConversationHandler.END
    lang = sender.get("language", "en")

    target_id = int(query.data.split(":")[2])
    target = db.get_user_by_id(target_id)
    if not target or not db.can_user_send_message_request(sender["id"], target_id):
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=t(lang, "chat_peer_unavailable")
            )
        return ConversationHandler.END

    context.user_data["req_target_id"] = target_id
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "ask_request_media", peer_name=target["display_name"] or "Member"),
            parse_mode=ParseMode.HTML,
        )
    return STATE_COMPOSE_REQUEST


async def receive_message_request_payload(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message:
        return ConversationHandler.END
    db.touch_user_activity(tg_user.id, tg_user.username)
    sender = db.get_user_by_tg_id(tg_user.id)
    if not sender:
        return ConversationHandler.END
    lang = sender.get("language", "en")

    target_id = context.user_data.get("req_target_id")
    target = db.get_user_by_id(int(target_id)) if target_id else None
    if not target or not db.can_user_send_message_request(sender["id"], target["id"]):
        await message.reply_text(t(lang, "chat_peer_unavailable"))
        return ConversationHandler.END

    media_type, text_content, file_id = _extract_media(message)
    if not media_type:
        await message.reply_text(
            t(lang, "ask_request_media", peer_name=target["display_name"] or "Member"),
            parse_mode=ParseMode.HTML,
        )
        return STATE_COMPOSE_REQUEST

    req_id = db.create_message_request(
        sender_id=sender["id"],
        recipient_id=target["id"],
        media_type=media_type,
        text_content=text_content,
        file_id=file_id,
    )

    peer_lang = target.get("language", "en")
    header = t(
        peer_lang,
        "request_incoming",
        sender_name=sender["display_name"] or "Member",
        sender_age=sender["age"],
        sender_city=sender["city"] or "",
        purposes=format_purposes(peer_lang, sender.get("purposes") or []),
        media_type=media_type,
    )
    decision_kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(peer_lang, "btn_accept_req"),
                    callback_data=f"req:accept:{req_id}",
                ),
                InlineKeyboardButton(
                    t(peer_lang, "btn_decline_req"),
                    callback_data=f"req:decline:{req_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    t(peer_lang, "btn_report"),
                    callback_data=f"chat:report:{sender['id']}:req-{req_id}",
                ),
            ],
        ]
    )
    try:
        await context.bot.send_message(
            chat_id=target["telegram_id"], text=header, parse_mode=ParseMode.HTML
        )
        await _send_relayed_payload(
            context=context,
            chat_id=target["telegram_id"],
            prefix_html="",
            media_type=media_type,
            text_content=text_content,
            file_id=file_id,
            reply_markup=decision_kb,
        )
    except Exception as exc:
        logger.warning("Failed delivering message request to user %s: %s", target["id"], exc)

    context.user_data.pop("req_target_id", None)
    await message.reply_text(
        t(lang, "request_sent", peer_name=target["display_name"] or "Member")
    )
    await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


async def cancel_compose_request(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    context.user_data.pop("req_target_id", None)
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if tg_user:
        user = db.get_user_by_tg_id(tg_user.id)
        lang = (user or {}).get("language", "en")
        if update.message:
            await update.message.reply_text(t(lang, "cancelled"))
        await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


async def handle_request_decision(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return
    db.touch_user_activity(update.effective_user.id, update.effective_user.username)
    recipient = db.get_user_by_tg_id(update.effective_user.id)
    if not recipient:
        await query.answer()
        return
    lang = recipient.get("language", "en")

    _, action, req_str = query.data.split(":")
    req_id = int(req_str)
    accept = action == "accept"
    updated = db.respond_message_request(req_id, recipient["id"], accept=accept)
    if not updated:
        await query.answer(t(lang, "chat_peer_unavailable"), show_alert=True)
        return

    await query.answer()
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except Exception:
        pass

    if not accept:
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=t(lang, "request_declined")
            )
        return

    sender = db.get_user_by_id(updated["sender_id"])
    if not sender:
        return

    open_rows = [
        [
            InlineKeyboardButton(
                t(lang, "btn_open_chat"),
                callback_data=f"chat:open:request:{req_id}",
            )
        ],
        *build_contact_action_rows(db, lang, recipient["id"], "request", req_id),
    ]
    open_kb = InlineKeyboardMarkup(open_rows)
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(
                lang,
                "request_accepted_recipient",
                peer_name=sender["display_name"] or "Member",
            ),
            reply_markup=open_kb,
            parse_mode=ParseMode.HTML,
        )

    sender_lang = sender.get("language", "en")
    sender_rows = [
        [
            InlineKeyboardButton(
                t(sender_lang, "btn_open_chat"),
                callback_data=f"chat:open:request:{req_id}",
            )
        ],
        *build_contact_action_rows(db, sender_lang, sender["id"], "request", req_id),
    ]
    sender_kb = InlineKeyboardMarkup(sender_rows)
    try:
        await context.bot.send_message(
            chat_id=sender["telegram_id"],
            text=t(
                sender_lang,
                "request_accepted_sender",
                peer_name=recipient["display_name"] or "Member",
            ),
            reply_markup=sender_kb,
            parse_mode=ParseMode.HTML,
        )
    except Exception as exc:
        logger.warning("Could not notify request sender %s: %s", sender["id"], exc)


async def show_pending_requests(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return
    db.touch_user_activity(tg_user.id, tg_user.username)
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return
    lang = user.get("language", "en")

    if update.callback_query:
        await update.callback_query.answer()

    pending = db.get_pending_requests_for_user(user["id"])
    if not pending:
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
        )
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=t(lang, "no_pending_requests"),
                reply_markup=kb,
            )
        return

    for req in pending[:5]:
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        t(lang, "btn_accept_req"),
                        callback_data=f"req:accept:{req['id']}",
                    ),
                    InlineKeyboardButton(
                        t(lang, "btn_decline_req"),
                        callback_data=f"req:decline:{req['id']}",
                    ),
                ],
                [
                    InlineKeyboardButton(
                        t(lang, "btn_report"),
                        callback_data=f"chat:report:{req['sender_id']}:req-{req['id']}",
                    ),
                ],
            ]
        )
        summary = (
            f"<b>{req['sender_name']}, {req['sender_age']}</b> ({req['sender_city']})\n"
            f"Type: {req['media_type']}\n"
            f"{req['text_content'] or ''}"
        ).strip()
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=summary,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )


# ---------------- Method A & Accepted Conversations Relay ----------------


async def show_matches_list(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return
    db.touch_user_activity(tg_user.id, tg_user.username)
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return
    lang = user.get("language", "en")
    if update.callback_query:
        await update.callback_query.answer()

    conversations = db.get_active_conversations(user["id"])
    if not conversations:
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
        )
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=t(lang, "no_matches"),
                reply_markup=kb,
            )
        return

    rows = [
        [
            InlineKeyboardButton(
                f"{c['peer_name']}, {c['peer_age']} ({c['peer_city']})",
                callback_data=f"chat:open:{c['conv_type']}:{c['ref_id']}",
            ),
            InlineKeyboardButton(
                t(lang, "btn_report"),
                callback_data=f"chat:report:{c['peer_id']}:{c['conv_type']}-{c['ref_id']}",
            ),
        ]
        for c in conversations
    ]
    rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")])
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "choose_conversation"),
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )


async def open_private_chat(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return ConversationHandler.END
    db.touch_user_activity(update.effective_user.id, update.effective_user.username)
    await query.answer()
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")

    _, _, conv_type, ref_str = query.data.split(":")
    ref_id = int(ref_str)
    peer = db.can_relay_between(user["id"], conv_type, ref_id)
    if not peer:
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=t(lang, "chat_peer_unavailable")
            )
        return ConversationHandler.END

    context.user_data["active_chat"] = {"conv_type": conv_type, "ref_id": ref_id}
    kb_rows = [
        *build_contact_action_rows(db, lang, user["id"], conv_type, ref_id),
        [
            InlineKeyboardButton(
                t(lang, "btn_report"),
                callback_data=f"chat:report:{peer['id']}:{conv_type}-{ref_id}",
            ),
            InlineKeyboardButton(t(lang, "btn_leave_chat"), callback_data="chat:leave"),
        ],
    ]
    kb = InlineKeyboardMarkup(kb_rows)
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "chat_started", peer_name=peer["display_name"] or "Member"),
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )
    return STATE_ACTIVE_CHAT


async def handle_share_telegram_link(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return
    db.touch_user_activity(update.effective_user.id, update.effective_user.username)
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        await query.answer()
        return
    lang = user.get("language", "en")

    parts = query.data.split(":")
    if len(parts) != 4 or parts[2] not in ("match", "request") or not parts[3].isdigit():
        await query.answer()
        return
    conv_type, ref_id = parts[2], int(parts[3])
    res = db.share_telegram_contact(user["id"], conv_type, ref_id)
    if not res or not res.get("allowed"):
        await query.answer(t(lang, "chat_peer_unavailable"), show_alert=True)
        return

    peer = res["peer"]
    await query.answer(t(lang, "btn_share_tg_link"))

    self_rows = []
    if res.get("peer_url") and res.get("peer_handle"):
        self_rows.append(
            [
                InlineKeyboardButton(
                    t(lang, "btn_open_telegram_dm", handle=res["peer_handle"]),
                    url=res["peer_url"],
                )
            ]
        )
    self_rows.append(
        [
            InlineKeyboardButton(
                t(lang, "btn_open_chat"),
                callback_data=f"chat:open:{conv_type}:{ref_id}",
            )
        ]
    )
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(
                lang,
                "tg_link_shared_self",
                handle=res["sharer_handle"],
                peer_name=peer.get("display_name") or "Member",
            ),
            reply_markup=InlineKeyboardMarkup(self_rows),
            parse_mode=ParseMode.HTML,
        )

    peer_lang = peer.get("language", "en")
    peer_rows = [
        [
            InlineKeyboardButton(
                t(peer_lang, "btn_open_telegram_dm", handle=res["sharer_handle"]),
                url=res["sharer_url"],
            )
        ]
    ]
    if res["mode"] == "consent" and not res.get("peer_also_shared"):
        peer_rows.append(
            [
                InlineKeyboardButton(
                    t(peer_lang, "btn_share_tg_link"),
                    callback_data=f"chat:share_tg:{conv_type}:{ref_id}",
                )
            ]
        )
    peer_rows.append(
        [
            InlineKeyboardButton(
                t(peer_lang, "btn_open_chat"),
                callback_data=f"chat:open:{conv_type}:{ref_id}",
            )
        ]
    )
    try:
        await context.bot.send_message(
            chat_id=peer["telegram_id"],
            text=t(
                peer_lang,
                "tg_link_shared_peer",
                peer_name=user.get("display_name") or "Member",
                handle=res["sharer_handle"],
            ),
            reply_markup=InlineKeyboardMarkup(peer_rows),
            parse_mode=ParseMode.HTML,
        )
    except Exception as exc:
        logger.warning("Could not deliver Telegram contact link to peer %s: %s", peer["id"], exc)


async def relay_chat_message(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message:
        return STATE_ACTIVE_CHAT
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return ConversationHandler.END
    db.touch_user_activity(tg_user.id, tg_user.username)
    sender = db.get_user_by_tg_id(tg_user.id)
    if not sender:
        return ConversationHandler.END
    lang = sender.get("language", "en")

    active = context.user_data.get("active_chat")
    if not active:
        return ConversationHandler.END

    peer = db.can_relay_between(sender["id"], active["conv_type"], active["ref_id"])
    if not peer:
        await message.reply_text(t(lang, "chat_peer_unavailable"))
        context.user_data.pop("active_chat", None)
        return ConversationHandler.END

    media_type, text_content, file_id = _extract_media(message)
    if not media_type:
        return STATE_ACTIVE_CHAT

    db.record_relay_message(
        conv_type=active["conv_type"],
        ref_id=active["ref_id"],
        sender_id=sender["id"],
        recipient_id=peer["id"],
        media_type=media_type,
        text_content=text_content,
        file_id=file_id,
    )

    peer_lang = peer.get("language", "en")
    reply_btn = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    t(peer_lang, "btn_open_chat"),
                    callback_data=f"chat:open:{active['conv_type']}:{active['ref_id']}",
                ),
                InlineKeyboardButton(
                    t(peer_lang, "btn_report"),
                    callback_data=f"chat:report:{sender['id']}:{active['conv_type']}-{active['ref_id']}",
                ),
            ]
        ]
    )
    prefix = t(peer_lang, "chat_relayed_prefix", sender_name=sender["display_name"] or "Member")
    try:
        await _send_relayed_payload(
            context=context,
            chat_id=peer["telegram_id"],
            prefix_html=prefix,
            media_type=media_type,
            text_content=text_content,
            file_id=file_id,
            reply_markup=reply_btn,
        )
    except Exception as exc:
        logger.warning("Relay failed to peer %s: %s", peer["id"], exc)

    return STATE_ACTIVE_CHAT


async def leave_private_chat(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    context.user_data.pop("active_chat", None)
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if update.callback_query:
        await update.callback_query.answer()
    if tg_user:
        await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


def build_message_request_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_message_request, pattern=r"^req:compose:\d+$")
        ],
        states={
            STATE_COMPOSE_REQUEST: [
                MessageHandler(
                    (filters.TEXT | filters.VOICE | filters.VIDEO | filters.VIDEO_NOTE)
                    & ~filters.COMMAND,
                    receive_message_request_payload,
                )
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel_compose_request)],
        allow_reentry=True,
    )


def build_private_chat_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                open_private_chat, pattern=r"^chat:open:(match|request):\d+$"
            )
        ],
        states={
            STATE_ACTIVE_CHAT: [
                CallbackQueryHandler(leave_private_chat, pattern=r"^chat:leave$"),
                CallbackQueryHandler(
                    handle_share_telegram_link,
                    pattern=r"^chat:share_tg:(match|request):\d+$",
                ),
                MessageHandler(
                    (filters.TEXT | filters.VOICE | filters.VIDEO | filters.VIDEO_NOTE)
                    & ~filters.COMMAND,
                    relay_chat_message,
                ),
            ]
        },
        fallbacks=[
            CommandHandler("menu", leave_private_chat),
            CommandHandler("cancel", leave_private_chat),
        ],
        allow_reentry=True,
    )
