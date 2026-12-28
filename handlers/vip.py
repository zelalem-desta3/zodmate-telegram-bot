"""VIP Membership, Payment Checkout, Manual Receipt Verification, and Subscription Management for Zodmate."""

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

from database import Database
from handlers.common import (
    reject_if_banned_or_restricted,
    safe_edit_message_text,
    send_main_menu,
    vip_tier_label,
)
from i18n import t
from services.payments import available_providers, create_checkout_session

logger = logging.getLogger("zodmate.vip")

STATE_PAYMENT_PROOF = 950


async def show_vip_plans(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user:
        return
    if await reject_if_banned_or_restricted(update, context, db, tg_user.id):
        return
    db.touch_user_activity(tg_user.id)
    user = db.get_user_by_tg_id(tg_user.id)
    if not user:
        return
    lang = user.get("language", "en")
    plans = db.list_vip_plans(active_only=True)

    rows = []
    for p in plans:
        name = p["name_am"] if lang == "am" else p["name_en"]
        rows.append(
            [
                InlineKeyboardButton(
                    f"{name} — {p['price_etb']:.0f} ETB / ${p['price_usd']:.2f} ({p['duration_days']}d)",
                    callback_data=f"vip:plan:{p['code']}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")])

    text = t(lang, "vip_overview", tier=vip_tier_label(user))
    if update.callback_query:
        await update.callback_query.answer()
        await safe_edit_message_text(
            update.callback_query,
            text,
            context=context,
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )
    elif update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=text,
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )


async def show_my_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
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
    payments = db.list_payments(user_id=user["id"], limit=5)

    status = "Active" if user["is_vip_active"] else ("Suspended" if user["vip_suspended"] else "Free")
    expires = user.get("vip_expires_at") or "-"
    badge = "Visible" if user.get("vip_badge_enabled") else "Hidden"
    history_lines = "\n".join(
        f"• #{p['id']} {p['plan_code']} ({p['provider']}) — {p['amount']} {p['currency']} [{p['status']}]"
        for p in payments
    )
    body = t(
        lang,
        "my_subscription",
        tier=vip_tier_label(user),
        status=status,
        expires=expires,
        badge=badge,
    )
    if history_lines:
        body += f"\n\n<b>Recent Transactions:</b>\n{history_lines}"

    rows = []
    if user["is_vip_active"]:
        rows.append(
            [InlineKeyboardButton("Cancel VIP Auto-Status", callback_data="vip:cancel_sub")]
        )
    rows.append([InlineKeyboardButton(t(lang, "menu_vip"), callback_data="menu:vip")])
    rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:home")])

    if update.callback_query:
        await update.callback_query.answer()
        await safe_edit_message_text(
            update.callback_query,
            body,
            context=context,
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )
    elif update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=body,
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )


async def handle_vip_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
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
    parts = query.data.split(":")

    if parts[1] == "plan" and len(parts) == 3:
        plan = db.get_vip_plan(parts[2])
        if not plan:
            await query.answer("Plan unavailable", show_alert=True)
            return
        await query.answer()
        providers = available_providers()
        rows = [
            [
                InlineKeyboardButton(
                    f"Pay with {prov.title()}",
                    callback_data=f"vip:pay:{plan['code']}:{prov}",
                )
            ]
            for prov in providers
        ]
        rows.append([InlineKeyboardButton(t(lang, "btn_back_menu"), callback_data="menu:vip")])
        await query.edit_message_text(
            f"<b>{plan['name_en']}</b>\n"
            f"Price: {plan['price_etb']:.0f} ETB / ${plan['price_usd']:.2f} USD\n"
            f"Duration: {plan['duration_days']} days\n\n"
            "Select a payment method (raw card details are never collected or stored):",
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )
        return

    if parts[1] == "cancel_sub":
        db.cancel_user_vip(update.effective_user.id)
        await query.answer("VIP membership cancelled.", show_alert=True)
        await show_my_subscription(update, context)
        return


async def start_vip_payment_proof(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return ConversationHandler.END
    db: Database = context.bot_data["db"]
    if await reject_if_banned_or_restricted(update, context, db, update.effective_user.id):
        return ConversationHandler.END
    await query.answer()
    user = db.get_user_by_tg_id(update.effective_user.id)
    if not user:
        return ConversationHandler.END

    _, _, plan_code, provider = query.data.split(":")
    plan = db.get_vip_plan(plan_code)
    if not plan:
        return ConversationHandler.END

    session = create_checkout_session(
        provider=provider,
        user_id=user["id"],
        plan_code=plan_code,
        plan_name=plan["name_en"],
        amount_etb=float(plan["price_etb"]),
        amount_usd=float(plan["price_usd"]),
    )
    currency = "USD" if provider == "stripe" else "ETB"
    amount = float(plan["price_usd"]) if currency == "USD" else float(plan["price_etb"])

    context.user_data["pending_vip_checkout"] = {
        "plan_code": plan_code,
        "provider": session.provider,
        "amount": amount,
        "currency": currency,
        "reference": session.reference,
    }

    text = session.instructions
    if session.checkout_url:
        text += f"\n\nCheckout link: {session.checkout_url}"
    text += "\n\nSend your receipt screenshot or transaction reference text now (or /cancel):"

    await query.edit_message_text(text, parse_mode=ParseMode.HTML)
    return STATE_PAYMENT_PROOF


async def receive_payment_proof(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    msg = update.message
    if not tg_user or not msg:
        return ConversationHandler.END
    user = db.get_user_by_tg_id(tg_user.id)
    checkout = context.user_data.pop("pending_vip_checkout", None)
    if not user or not checkout:
        return ConversationHandler.END

    proof_file_id = msg.photo[-1].file_id if msg.photo else None
    ref_text = (msg.caption or msg.text or checkout["reference"]).strip()

    payment_id = db.create_payment(
        user_id=user["id"],
        plan_code=checkout["plan_code"],
        provider=checkout["provider"],
        amount=checkout["amount"],
        currency=checkout["currency"],
        provider_ref=ref_text[:120],
        proof_file_id=proof_file_id,
    )
    await msg.reply_text(
        f"Payment submission <b>#{payment_id}</b> received! A Payment Administrator will verify it shortly.",
        parse_mode=ParseMode.HTML,
    )
    await send_main_menu(update, context, db, tg_user.id)
    return ConversationHandler.END


async def cancel_vip_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("pending_vip_checkout", None)
    db: Database = context.bot_data["db"]
    if update.effective_user:
        await send_main_menu(update, context, db, update.effective_user.id)
    return ConversationHandler.END


def build_vip_payment_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                start_vip_payment_proof,
                pattern=r"^vip:pay:[a-z]+:(telebirr|chapa|stripe|manual)$",
            )
        ],
        states={
            STATE_PAYMENT_PROOF: [
                MessageHandler(
                    (filters.PHOTO | filters.TEXT) & ~filters.COMMAND,
                    receive_payment_proof,
                )
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel_vip_payment)],
        allow_reentry=True,
    )
