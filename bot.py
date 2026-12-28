"""Main entrypoint for Zodmate – AI Companion & Soulmate Finder Telegram Platform."""

from __future__ import annotations

import logging

from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp, Update, WebAppInfo
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from config import settings
from database import Database
from handlers.admin import (
    build_announcement_handler,
    cmd_admin,
    cmd_announce,
    cmd_announce_filter,
    cmd_announce_selected,
    cmd_announce_user,
    cmd_clear_media,
    cmd_find_user,
    cmd_grant_vip,
    cmd_identity,
    cmd_manual_intro,
    cmd_reply_user,
    cmd_set_admin_role,
    cmd_set_vip_price,
    cmd_suspend,
    cmd_suspend_vip,
    cmd_unsuspend,
    handle_admin_callback,
)
from handlers.ai_companion import build_ai_companion_handler
from handlers.common import (
    reject_if_banned_or_restricted,
    safe_edit_message_text,
    send_main_menu,
    show_my_public_profile,
)
from handlers.discovery import (
    build_manual_filter_handler,
    handle_discovery_action,
    handle_manual_match_callback,
    show_blocked_users,
    show_likes_view,
    show_manual_match_menu,
    show_mutual_likes_view,
    show_next_profile,
)
from handlers.messaging import (
    build_message_request_handler,
    build_private_chat_handler,
    handle_request_decision,
    handle_share_telegram_link,
    show_matches_list,
    show_pending_requests,
)
from handlers.onboarding import build_onboarding_handler
from handlers.safety import (
    build_appeal_handler,
    build_report_handler,
    handle_emergency_safety_callback,
)
from handlers.safety_admin import (
    cmd_confirm_ban,
    cmd_safety,
    cmd_safety_assign,
    cmd_safety_note,
    cmd_safety_search,
    handle_safety_admin_callback,
)
from handlers.settings import (
    build_settings_edit_handler,
    handle_settings_action,
    show_settings,
)
from handlers.support import (
    build_contact_admin_handler,
    handle_intro_consent_callback,
)
from handlers.verification import build_verification_resubmit_handler
from handlers.vip import (
    build_vip_payment_handler,
    handle_vip_callback,
    show_my_subscription,
    show_vip_plans,
)
from i18n import t
from utils.logging_config import setup_logging

logger = logging.getLogger("zodmate.main")


async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(
        update, context, db, tg_user.id, allow_restricted=True
    ):
        return
    user = db.get_user_by_tg_id(tg_user.id)
    if not user or not user["registration_complete"]:
        if update.message:
            await update.message.reply_text("Please complete registration first with /start.")
        return
    db.touch_user_activity(tg_user.id, tg_user.username)
    await send_main_menu(update, context, db, tg_user.id)


async def handle_menu_callback(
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
    db.touch_user_activity(update.effective_user.id, update.effective_user.username)
    action = query.data.split(":", 1)[1]

    if action == "home":
        await query.answer()
        await send_main_menu(update, context, db, update.effective_user.id)
    elif action == "discover":
        await show_next_profile(update, context)
    elif action == "manual_match":
        await show_manual_match_menu(update, context)
    elif action == "my_profile":
        await show_my_public_profile(update, context)
    elif action == "likes":
        await show_likes_view(update, context)
    elif action == "mutual_likes":
        await show_mutual_likes_view(update, context)
    elif action == "matches":
        await show_matches_list(update, context)
    elif action == "requests":
        await show_pending_requests(update, context)
    elif action == "vip":
        await show_vip_plans(update, context)
    elif action == "subscription":
        await show_my_subscription(update, context)
    elif action == "settings":
        await show_settings(update, context)
    elif action == "blocked":
        await show_blocked_users(update, context)
    elif action == "help":
        await query.answer()
        user = db.get_user_by_tg_id(update.effective_user.id)
        lang = (user or {}).get("language", "en")
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")]]
        )
        await safe_edit_message_text(
            query,
            t(lang, "privacy_notice"),
            context=context,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )


async def maintenance_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    result = db.run_inactivity_maintenance(
        hide_days=settings.inactive_hide_days,
        dormant_days=settings.dormant_days,
    )
    if result["newly_dormant_tg_ids"]:
        logger.info(
            "Marked %d account(s) dormant after %d days of inactivity.",
            len(result["newly_dormant_tg_ids"]),
            settings.dormant_days,
        )

    purged = db.purge_expired_evidence()
    if purged:
        logger.info("Purged %d expired closed evidence item(s).", purged)

    expiring = db.get_expiring_vip_users(within_days=3)
    for u in expiring:
        try:
            await context.bot.send_message(
                chat_id=u["telegram_id"],
                text=t(
                    u.get("language", "en"),
                    "vip_renew_reminder",
                    days_left=3,
                    expires_at=u.get("vip_expires_at") or "",
                ),
                parse_mode=ParseMode.HTML,
            )
            db.update_user_fields(u["telegram_id"], vip_renewal_notified=1)
        except Exception:
            pass


async def global_error_handler(
    update: object, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if isinstance(context.error, BadRequest) and "message is not modified" in str(context.error).lower():
        logger.debug("Ignored benign Telegram BadRequest (message not modified)")
        return
    logger.exception("Unhandled exception while processing update %s", update, exc_info=context.error)


async def post_init(app: Application) -> None:
    """Sync public member-facing commands while keeping admin/safety commands hidden."""
    public_commands = [
        BotCommand("start", "Register, verify profile, or open Zodmate"),
        BotCommand("menu", "Open the Zodmate main menu"),
        BotCommand("zodmate", "Chat with Zodmate AI Romantic Companion"),
        BotCommand("discover", "Browse and match with verified people"),
        BotCommand("matches", "View your mutual matches and chats"),
        BotCommand("requests", "View incoming message requests"),
        BotCommand("vip", "View VIP membership plans and priority perks"),
        BotCommand("settings", "Language, privacy, and account settings"),
    ]
    try:
        await app.bot.set_my_commands(public_commands)
        logger.info("Synced %d public Telegram bot commands.", len(public_commands))
        if settings.mini_app_url.startswith("https://"):
            await app.bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(
                    text="Open Zodmate",
                    web_app=WebAppInfo(url=settings.mini_app_url),
                )
            )
            logger.info("Configured Telegram MenuButtonWebApp -> %s", settings.mini_app_url)
    except Exception as exc:
        logger.warning("Could not sync public bot commands on startup: %s", exc)


def build_application() -> Application:
    if not settings.telegram_bot_token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is not set. Run 'python3 setup_bot.py' or configure .env before starting Zodmate."
        )

    db = Database(settings.database_path)
    db.init_db()

    app = ApplicationBuilder().token(settings.telegram_bot_token).post_init(post_init).build()
    app.bot_data["db"] = db

    # ConversationHandlers
    app.add_handler(build_onboarding_handler())
    app.add_handler(build_verification_resubmit_handler())
    app.add_handler(build_ai_companion_handler())
    app.add_handler(build_message_request_handler())
    app.add_handler(build_private_chat_handler())
    app.add_handler(build_report_handler())
    app.add_handler(build_appeal_handler())
    app.add_handler(build_manual_filter_handler())
    app.add_handler(build_settings_edit_handler())
    app.add_handler(build_contact_admin_handler())
    app.add_handler(build_vip_payment_handler())
    app.add_handler(build_announcement_handler())

    # Member commands
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("discover", show_next_profile))
    app.add_handler(CommandHandler("matches", show_matches_list))
    app.add_handler(CommandHandler("requests", show_pending_requests))
    app.add_handler(CommandHandler("vip", show_vip_plans))
    app.add_handler(CommandHandler("settings", show_settings))

    # Admin & Safety commands (hidden from member menu)
    app.add_handler(CommandHandler("admin", cmd_admin))
    app.add_handler(CommandHandler("safety", cmd_safety))
    app.add_handler(CommandHandler("safety_search", cmd_safety_search))
    app.add_handler(CommandHandler("safety_note", cmd_safety_note))
    app.add_handler(CommandHandler("safety_assign", cmd_safety_assign))
    app.add_handler(CommandHandler("confirm_ban", cmd_confirm_ban))
    app.add_handler(CommandHandler("identity", cmd_identity))
    app.add_handler(CommandHandler("find_user", cmd_find_user))
    app.add_handler(CommandHandler("reply_user", cmd_reply_user))
    app.add_handler(CommandHandler("announce", cmd_announce))
    app.add_handler(CommandHandler("announce_user", cmd_announce_user))
    app.add_handler(CommandHandler("announce_selected", cmd_announce_selected))
    app.add_handler(CommandHandler("announce_filter", cmd_announce_filter))
    app.add_handler(CommandHandler("grant_vip", cmd_grant_vip))
    app.add_handler(CommandHandler("suspend_vip", cmd_suspend_vip))
    app.add_handler(CommandHandler("set_vip_price", cmd_set_vip_price))
    app.add_handler(CommandHandler("manual_intro", cmd_manual_intro))
    app.add_handler(CommandHandler("set_admin_role", cmd_set_admin_role))
    app.add_handler(CommandHandler("clear_media", cmd_clear_media))
    app.add_handler(CommandHandler("suspend", cmd_suspend))
    app.add_handler(CommandHandler("unsuspend", cmd_unsuspend))

    # Callback routers
    app.add_handler(
        CallbackQueryHandler(
            handle_menu_callback,
            pattern=r"^menu:(home|discover|manual_match|my_profile|likes|mutual_likes|matches|requests|vip|subscription|settings|blocked|help)$",
        )
    )
    app.add_handler(
        CallbackQueryHandler(
            handle_discovery_action, pattern=r"^disc:(like|dislike|pass|block|unblock):\d+$"
        )
    )
    app.add_handler(
        CallbackQueryHandler(
            handle_manual_match_callback,
            pattern=r"^mm:(purpose:[a-z_]+|active:\d+|vip_toggle|run|reset)$",
        )
    )
    app.add_handler(
        CallbackQueryHandler(handle_request_decision, pattern=r"^req:(accept|decline):\d+$")
    )
    app.add_handler(
        CallbackQueryHandler(
            handle_share_telegram_link,
            pattern=r"^chat:share_tg:(match|request):\d+$",
        )
    )
    app.add_handler(
        CallbackQueryHandler(handle_intro_consent_callback, pattern=r"^intro:(accept|decline):\d+$")
    )
    app.add_handler(
        CallbackQueryHandler(
            handle_settings_action,
            pattern=r"^settings:(lang|setlang:[a-z]{2}|vip_badge|hide_profile|remove_photo|delete_ask|delete_confirm)$",
        )
    )
    app.add_handler(
        CallbackQueryHandler(
            handle_vip_callback, pattern=r"^vip:(plan:[a-z]+|cancel_sub)$"
        )
    )
    app.add_handler(
        CallbackQueryHandler(handle_emergency_safety_callback, pattern=r"^safety_user:.+$")
    )
    app.add_handler(
        CallbackQueryHandler(handle_safety_admin_callback, pattern=r"^safety:.+$")
    )
    app.add_handler(CallbackQueryHandler(handle_admin_callback, pattern=r"^admin:.+$"))

    app.add_error_handler(global_error_handler)

    if app.job_queue is not None:
        app.job_queue.run_repeating(maintenance_job, interval=86400, first=60)

    return app


def main() -> None:
    setup_logging(settings.log_level, settings.log_file)
    logger.info("Initializing Zodmate – AI Companion & Soulmate Finder...")
    app = build_application()
    logger.info("Zodmate bot is polling for Telegram updates...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
