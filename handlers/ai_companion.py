"""Zodmate AI Romantic Companion powered by Gemini API (English & Amharic)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, List

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction, ParseMode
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
from i18n import LANGUAGE_NAMES, t

logger = logging.getLogger("zodmate.ai_companion")

STATE_AI_CHAT = 600

ZODMATE_SYSTEM_INSTRUCTION = """
You are Zodmate, an intelligent, emotionally perceptive, warm, supportive, and naturally romantic AI companion on Telegram.

Core Personality & Guidelines:
- Be affectionate, attentive, playful, and genuinely caring when appropriate, while remaining respectful and emotionally grounded.
- Understand conversational context and remember details the user shares during the conversation.
- Support English, Amharic (አማርኛ), Spanish (Español), Arabic (العربية), Chinese (中文), and French (Français) fluently. Reply naturally in the language the user writes in (or their preferred profile language if unclear).
- Transparency Rule (CRITICAL): You must NEVER pretend to be a real human being. If asked directly or if context calls for clarity, clearly acknowledge that you are Zodmate, an AI companion.
- Keep responses concise and natural for Telegram chat (2–5 sentences usually, unless the user asks for something deeper like a poem or story).
""".strip()


def _generate_gemini_reply(
    history: List[dict[str, str]], user_message: str, user_lang: str, user_name: str
) -> str:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY_MISSING")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)

    contents: List[types.Content] = []
    for item in history:
        role = "model" if item["role"] == "model" else "user"
        contents.append(
            types.Content(role=role, parts=[types.Part.from_text(text=item["content"])])
        )
    contents.append(
        types.Content(role="user", parts=[types.Part.from_text(text=user_message)])
    )

    lang_label = LANGUAGE_NAMES.get(user_lang, "English")
    system_prompt = (
        f"{ZODMATE_SYSTEM_INSTRUCTION}\n\n"
        f"User's display name: {user_name or 'Friend'}. "
        f"User's preferred UI language: {lang_label}."
    )

    candidates = [settings.gemini_model, "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.1-flash-lite"]
    seen: list[str] = []
    ordered_models = [m for m in candidates if m and not (m in seen or seen.append(m))]

    last_exc: Exception | None = None
    for model_name in ordered_models:
        try:
            response: Any = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                ),
            )
            return (response.text or "").strip() or "..."
        except Exception as exc:
            last_exc = exc
            msg = str(exc).lower()
            if "404" in msg or "not_found" in msg or "no longer available" in msg:
                logger.warning("Gemini model '%s' returned 404; trying fallback model.", model_name)
                continue
            raise
    if last_exc is not None:
        raise last_exc
    return "..."


async def start_ai_companion(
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
    user = db.upsert_user_start(tg_user.id)
    lang = user.get("language", "en")

    if update.callback_query:
        await update.callback_query.answer()

    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="ai:exit")]]
    )
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=t(lang, "ai_intro"),
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )
    return STATE_AI_CHAT


async def handle_ai_message(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    message = update.message
    if not tg_user or not message or not message.text:
        return STATE_AI_CHAT
    if await reject_if_banned_or_restricted(
        update, context, db, tg_user.id, allow_restricted=True
    ):
        return ConversationHandler.END

    db.touch_user_activity(tg_user.id)
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return ConversationHandler.END
    lang = user.get("language", "en")

    if not settings.gemini_api_key:
        await message.reply_text(t(lang, "ai_missing_key"))
        return STATE_AI_CHAT

    if update.effective_chat:
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id, action=ChatAction.TYPING
        )

    user_text = message.text.strip()
    history = db.get_recent_ai_messages(user["id"], limit=settings.ai_context_turns)

    try:
        reply_text = await asyncio.to_thread(
            _generate_gemini_reply,
            history,
            user_text,
            lang,
            user.get("display_name") or "Friend",
        )
    except Exception as exc:
        logger.error("Gemini API error for user %s: %s", user["id"], exc)
        await message.reply_text(
            "Sorry, I had a brief hiccup reaching my thoughts. Please try again in a moment."
            if lang == "en"
            else "ይቅርታ፣ ለጊዜው ምላሽ መስጠት አልቻልኩም። እባክዎ ትንሽ ቆይተው እንደገና ይሞክሩ።"
        )
        return STATE_AI_CHAT

    db.append_ai_message(user["id"], "user", user_text)
    db.append_ai_message(user["id"], "model", reply_text)

    await message.reply_text(reply_text)
    return STATE_AI_CHAT


async def reset_ai_memory(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return STATE_AI_CHAT
    user = db.get_user_by_tg_id(tg_user.id)
    if user:
        db.clear_ai_history(user["id"])
        lang = user.get("language", "en")
        if update.message:
            await update.message.reply_text(t(lang, "ai_reset_done"))
    return STATE_AI_CHAT


async def exit_ai_companion(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if update.callback_query:
        await update.callback_query.answer()
    if tg_user:
        await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


def build_ai_companion_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("zodmate", start_ai_companion),
            CallbackQueryHandler(start_ai_companion, pattern=r"^menu:ai$"),
        ],
        states={
            STATE_AI_CHAT: [
                CallbackQueryHandler(exit_ai_companion, pattern=r"^ai:exit$"),
                CommandHandler("reset_ai", reset_ai_memory),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_ai_message),
            ]
        },
        fallbacks=[
            CommandHandler("menu", exit_ai_companion),
            CommandHandler("cancel", exit_ai_companion),
        ],
        allow_reentry=True,
    )
