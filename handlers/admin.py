"""Advanced RBAC Administrator Console for Zodmate."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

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

from config import settings
from database import ADMIN_ROLES, Database, utc_now_iso
from i18n import LANGUAGE_NAMES, SUPPORTED_LANGUAGES, format_purposes, t
from services.ai_admin import analyze_safety_flags, generate_ai_match_recommendations

logger = logging.getLogger("zodmate.admin")


def _admin_menu_keyboard(db: Database, tg_id: int) -> InlineKeyboardMarkup:
    rows = []
    if db.has_admin_capability(tg_id, "verify"):
        rows.append(
            [InlineKeyboardButton("1. Pending Verifications", callback_data="admin:verifications")]
        )
    if db.has_admin_capability(tg_id, "users"):
        rows.append(
            [
                InlineKeyboardButton("2. All Users", callback_data="admin:users:all"),
                InlineKeyboardButton("Inactive Users", callback_data="admin:users:inactive"),
            ]
        )
    if db.has_admin_capability(tg_id, "safety"):
        rows.append(
            [
                InlineKeyboardButton("3. Safety & Reports Dashboard", callback_data="safety:dash:all"),
                InlineKeyboardButton("AI Safety Triage", callback_data="admin:safety_ai"),
            ]
        )
    if db.has_admin_capability(tg_id, "payments"):
        rows.append(
            [
                InlineKeyboardButton("4. Pending Payments", callback_data="admin:payments"),
                InlineKeyboardButton("VIP Plans & Prices", callback_data="admin:vip_plans"),
            ]
        )
    if db.has_admin_capability(tg_id, "support"):
        rows.append(
            [InlineKeyboardButton("5. User Support Inbox", callback_data="admin:support_inbox")]
        )
    if db.has_admin_capability(tg_id, "announce"):
        rows.append(
            [
                InlineKeyboardButton(
                    "5b. Send Announcement (All / Single / Selected / Filtered)",
                    callback_data="ann:start",
                )
            ]
        )
    if db.has_admin_capability(tg_id, "ai_matchmaking"):
        rows.append(
            [
                InlineKeyboardButton("6. Run AI Matchmaker", callback_data="admin:ai_match_run"),
                InlineKeyboardButton("Review Recommendations", callback_data="admin:ai_match_list"),
            ]
        )
    if db.has_admin_capability(tg_id, "stats"):
        rows.append(
            [
                InlineKeyboardButton("7. Platform Stats", callback_data="admin:stats"),
                InlineKeyboardButton("Inactivity Sweep", callback_data="admin:inactivity"),
            ]
        )
    if db.has_admin_capability(tg_id, "settings"):
        rows.append(
            [
                InlineKeyboardButton("Discovery Rules", callback_data="admin:rules"),
                InlineKeyboardButton("Media & Verification Controls", callback_data="admin:media_controls"),
            ]
        )
        rows.append(
            [InlineKeyboardButton("Audit Logs", callback_data="admin:audit")]
        )
    if db.has_admin_capability(tg_id, "manage_roles"):
        rows.append(
            [InlineKeyboardButton("Admin Roles (RBAC)", callback_data="admin:roles")]
        )
    return InlineKeyboardMarkup(rows)


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    tg_id = update.effective_user.id
    role = db.get_admin_role(tg_id)
    if not role:
        user = db.get_user_by_tg_id(tg_id)
        lang = (user or {}).get("language", "en")
        await update.message.reply_text(t(lang, "admin_only"))
        return

    stats = db.get_admin_stats()
    text = (
        f"<b>Zodmate Admin Console</b> (Role: <code>{role}</code>)\n\n"
        f"Users: <b>{stats['total_users']}</b> (Verified: {stats['verified_users']}, VIP: {stats['vip_users']}, Banned: {stats['banned_users']})\n"
        f"Pending Verifications: <b>{stats['pending_verifications']}</b> · Pending Payments: <b>{stats['pending_payments']}</b>\n"
        f"Open Reports: <b>{stats['open_reports']}</b> (Urgent: {stats['urgent_reports']}) · Pending Appeals: <b>{stats['pending_appeals']}</b>\n"
        f"Active 24h / 7d: <b>{stats['active_24h']} / {stats['active_7d']}</b> · Matches: <b>{stats['total_matches']}</b>\n\n"
        "<b>Admin Commands:</b>\n"
        "<code>/safety</code> — Open Safety &amp; Reports Dashboard\n"
        "<code>/identity &lt;user_id&gt;</code> — View Layer B private identity (audited)\n"
        "<code>/find_user &lt;query&gt;</code> — Search users by name/city/ID\n"
        "<code>/reply_user &lt;user_id&gt; &lt;msg&gt;</code> — Private reply to user\n"
        "<code>/announce &lt;message&gt;</code> — Broadcast to all users\n"
        "<code>/announce_user &lt;user_id&gt; &lt;message&gt;</code> — Single user announcement\n"
        "<code>/announce_selected &lt;id1,id2&gt; &lt;message&gt;</code> — Selected users\n"
        "<code>/announce_filter &lt;k=v ...&gt; | &lt;message&gt;</code> — Filtered users\n"
        "<code>/manual_intro &lt;user_a_id&gt; &lt;user_b_id&gt; &lt;note&gt;</code> — Recommend pair\n"
        "<code>/grant_vip &lt;user_id&gt; &lt;monthly|quarterly|yearly&gt; &lt;days&gt;</code>\n"
        "<code>/suspend_vip &lt;user_id&gt; &lt;reason&gt;</code> · <code>/set_vip_price &lt;code&gt; &lt;days&gt; &lt;etb&gt; &lt;usd&gt;</code>\n"
        "<code>/suspend &lt;user_id&gt; &lt;reason&gt;</code> · <code>/unsuspend &lt;user_id&gt;</code>\n"
        "<code>/clear_media &lt;user_id&gt;</code> — Clear user photo &amp; verification refs\n"
        "<code>/confirm_ban &lt;user_id&gt; &lt;report_id_or_0&gt; &lt;reason&gt;</code> (Super Admin)\n"
        "<code>/set_admin_role &lt;tg_id&gt; &lt;role|none&gt;</code> (Super Admin)"
    )
    await update.message.reply_text(
        text, reply_markup=_admin_menu_keyboard(db, tg_id), parse_mode=ParseMode.HTML
    )


async def cmd_identity(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "identity"):
        await update.message.reply_text("Permission denied (requires identity privilege).")
        return
    args = context.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text("Usage: /identity <internal_user_id>")
        return
    bundle = db.get_private_identity_for_admin(
        update.effective_user.id, int(args[0]), reason="Command /identity inspection"
    )
    if not bundle:
        await update.message.reply_text("User not found.")
        return
    u = bundle["user"]
    text = (
        f"<b>Layer B Private Identity (Audited) — User #{u['id']}</b>\n"
        f"Telegram ID: <code>{u['telegram_id']}</code>\n"
        f"Username: @{u['telegram_username'] or 'none'}\n"
        f"Display Name: {u['display_name']} ({u['age']}) · {u['city']}\n"
        f"Verification: {u['verification_status']} · Suspended: {bool(u['is_suspended'])} · Banned: {bool(u['is_permanently_banned'])}\n"
        f"VIP Tier: {u['vip_tier']} (Expires: {u['vip_expires_at'] or '-'})\n"
        f"Payments: {len(bundle['payments'])} · Reports against: {len(bundle['reports_against'])}\n"
        f"Admin thread msgs: {len(bundle['admin_messages'])}"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def cmd_find_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "users"):
        return
    q = " ".join(context.args or [])
    users = db.list_users_for_admin(search=q, limit=10)
    if not users:
        await update.message.reply_text("No matching users found.")
        return
    lines = [
        f"• #{u['id']} <b>{u['display_name'] or 'Unfinished'}</b> ({u['age'] or '-'}) · {u['city'] or '-'} "
        f"[{u['verification_status']}] VIP:{u['vip_tier']}"
        + (" [BANNED]" if u.get("is_permanently_banned") else "")
        for u in users
    ]
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


async def cmd_clear_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "settings"):
        await update.message.reply_text("Permission denied (requires settings privilege).")
        return
    args = context.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text("Usage: /clear_media <internal_user_id>")
        return
    target_id = int(args[0])
    ok = db.clear_user_media(update.effective_user.id, target_id, clear_photo=True, clear_video=True)
    if not ok:
        await update.message.reply_text("User not found.")
        return
    await update.message.reply_text(
        f"Cleared profile photo and verification media references for User #{target_id}."
    )


async def cmd_reply_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "support"):
        await update.message.reply_text("Permission denied.")
        return
    args = context.args or []
    if len(args) < 2 or not args[0].isdigit():
        await update.message.reply_text("Usage: /reply_user <internal_user_id> <message>")
        return
    target = db.get_user_by_id(int(args[0]))
    if not target:
        await update.message.reply_text("User not found.")
        return
    msg_text = " ".join(args[1:])
    db.create_admin_message(
        user_id=target["id"],
        sender_role="admin",
        sender_tg_id=update.effective_user.id,
        message_text=msg_text,
    )
    db.log_audit(
        actor_tg_id=update.effective_user.id,
        action="admin_reply_user",
        target_user_id=target["id"],
        reason=msg_text[:120],
    )
    lang = target.get("language", "en")
    try:
        await context.bot.send_message(
            chat_id=target["telegram_id"],
            text=t(lang, "admin_reply_banner", timestamp=utc_now_iso(), text=msg_text),
            parse_mode=ParseMode.HTML,
        )
        await update.message.reply_text(f"Private reply delivered to User #{target['id']}.")
    except Exception as exc:
        await update.message.reply_text(f"Saved in history, but Telegram delivery failed: {exc}")


async def _deliver_announcement(
    context: ContextTypes.DEFAULT_TYPE,
    db: Database,
    actor_tg_id: int,
    target_mode: str,
    filter_summary: str,
    msg_text: str,
    recipients: List[Dict[str, Any]],
) -> int:
    now = utc_now_iso()
    db.record_announcement_broadcast(
        actor_tg_id=actor_tg_id,
        target_mode=target_mode,
        filter_summary=filter_summary,
        message_text=msg_text,
        recipients=recipients,
    )
    sent = 0
    for u in recipients:
        try:
            await context.bot.send_message(
                chat_id=u["telegram_id"],
                text=t(
                    u.get("language", "en"),
                    "admin_announcement_banner",
                    timestamp=now,
                    text=msg_text,
                ),
                parse_mode=ParseMode.HTML,
            )
            sent += 1
        except Exception:
            pass
    return sent


def parse_announcement_filter_tokens(raw_tokens: str) -> tuple[Dict[str, Any], str]:
    filters_dict: Dict[str, Any] = {}
    parts_desc: List[str] = []
    for token in raw_tokens.strip().split():
        if "=" not in token:
            continue
        k, v = token.split("=", 1)
        k = k.strip().lower()
        v = v.strip()
        if not v:
            continue
        if k in ("lang", "language") and v.lower() in SUPPORTED_LANGUAGES:
            filters_dict["language"] = v.lower()
            parts_desc.append(f"lang={v.lower()}")
        elif k in ("ver", "verification") and v.lower() in ("approved", "pending", "rejected", "unsubmitted"):
            filters_dict["verification_status"] = v.lower()
            parts_desc.append(f"ver={v.lower()}")
        elif k == "vip" and v in ("1", "true", "yes"):
            filters_dict["vip_only"] = True
            parts_desc.append("vip=1")
        elif k == "vip" and v in ("0", "false", "no"):
            filters_dict["free_only"] = True
            parts_desc.append("vip=0")
        elif k == "city":
            filters_dict["city"] = v.replace("_", " ")
            parts_desc.append(f"city~{filters_dict['city']}")
        elif k == "gender" and v.lower() in ("woman", "man", "non_binary"):
            filters_dict["gender"] = v.lower()
            parts_desc.append(f"gender={v.lower()}")
        elif k == "min_age" and v.isdigit():
            filters_dict["min_age"] = int(v)
            parts_desc.append(f"min_age={v}")
        elif k == "max_age" and v.isdigit():
            filters_dict["max_age"] = int(v)
            parts_desc.append(f"max_age={v}")
        elif k == "purpose":
            filters_dict["purpose"] = v.lower()
            parts_desc.append(f"purpose={v.lower()}")
        elif k == "active_days" and v.isdigit():
            filters_dict["active_within_days"] = int(v)
            parts_desc.append(f"active<={v}d")
    return filters_dict, (", ".join(parts_desc) if parts_desc else "custom filter")


async def cmd_announce(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "announce"):
        await update.message.reply_text("Permission denied.")
        return
    msg_text = " ".join(context.args or []).strip()
    if not msg_text:
        await update.message.reply_text("Usage: /announce <announcement text>")
        return
    recipients = db.select_announcement_recipients(mode="all")
    sent = await _deliver_announcement(
        context, db, update.effective_user.id, "all", "All active users", msg_text, recipients
    )
    await update.message.reply_text(
        f"Announcement delivered to {sent}/{len(recipients)} user(s) (mode: all)."
    )


async def cmd_announce_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "announce"):
        await update.message.reply_text("Permission denied.")
        return
    args = context.args or []
    if len(args) < 2 or not args[0].isdigit():
        await update.message.reply_text("Usage: /announce_user <internal_user_id> <message>")
        return
    uid = int(args[0])
    msg_text = " ".join(args[1:]).strip()
    recipients = db.select_announcement_recipients(mode="single", user_id=uid)
    if not recipients:
        await update.message.reply_text(f"User #{uid} not found or banned/suspended.")
        return
    sent = await _deliver_announcement(
        context, db, update.effective_user.id, "single", f"User #{uid}", msg_text, recipients
    )
    await update.message.reply_text(f"Single-user announcement delivered to {sent} user (#{uid}).")


async def cmd_announce_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "announce"):
        await update.message.reply_text("Permission denied.")
        return
    args = context.args or []
    if len(args) < 2:
        await update.message.reply_text(
            "Usage: /announce_selected <id1,id2,id3> <message>"
        )
        return
    raw_ids = [p.strip() for p in args[0].split(",") if p.strip().isdigit()]
    user_ids = [int(x) for x in raw_ids]
    msg_text = " ".join(args[1:]).strip()
    recipients = db.select_announcement_recipients(mode="selected", user_ids=user_ids)
    if not recipients:
        await update.message.reply_text("No eligible recipients found for those user IDs.")
        return
    summary = f"Selected IDs: {','.join(str(u['id']) for u in recipients)}"
    sent = await _deliver_announcement(
        context, db, update.effective_user.id, "selected", summary, msg_text, recipients
    )
    await update.message.reply_text(
        f"Selected announcement delivered to {sent}/{len(recipients)} user(s)."
    )


async def cmd_announce_filter(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "announce"):
        await update.message.reply_text("Permission denied.")
        return
    raw = " ".join(context.args or []).strip()
    if "|" not in raw:
        await update.message.reply_text(
            "Usage: /announce_filter <lang=am vip=1 ver=approved city=Addis gender=woman min_age=20 max_age=35> | <message>"
        )
        return
    filter_part, msg_text = [s.strip() for s in raw.split("|", 1)]
    if not msg_text:
        await update.message.reply_text("Please include an announcement message after '|'.")
        return
    filters_dict, summary = parse_announcement_filter_tokens(filter_part)
    recipients = db.select_announcement_recipients(mode="filtered", filters=filters_dict)
    if not recipients:
        await update.message.reply_text(f"0 active users matched filter ({summary}).")
        return
    sent = await _deliver_announcement(
        context, db, update.effective_user.id, "filtered", summary, msg_text, recipients
    )
    await update.message.reply_text(
        f"Filtered announcement ({summary}) delivered to {sent}/{len(recipients)} user(s)."
    )


async def cmd_grant_vip(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "vip"):
        return
    args = context.args or []
    if len(args) < 3 or not args[0].isdigit() or not args[2].isdigit():
        await update.message.reply_text("Usage: /grant_vip <user_id> <monthly|quarterly|yearly> <days>")
        return
    u = db.grant_complimentary_vip(
        actor_tg_id=update.effective_user.id,
        user_id=int(args[0]),
        plan_code=args[1],
        days=int(args[2]),
        reason="Complimentary VIP via admin command",
    )
    await update.message.reply_text(
        f"Complimentary VIP granted to User #{args[0]}." if u else "User not found."
    )


async def cmd_suspend_vip(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "vip"):
        return
    args = context.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text("Usage: /suspend_vip <user_id> <reason>")
        return
    u = db.set_vip_suspension(
        actor_tg_id=update.effective_user.id,
        user_id=int(args[0]),
        suspended=True,
        reason=" ".join(args[1:]) or "Admin VIP suspension",
    )
    await update.message.reply_text(f"VIP suspended for User #{args[0]}." if u else "User not found.")


async def cmd_set_vip_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "vip"):
        return
    args = context.args or []
    if len(args) != 4:
        await update.message.reply_text(
            "Usage: /set_vip_price <monthly|quarterly|yearly> <days> <etb> <usd>"
        )
        return
    plan = db.update_vip_plan(
        actor_tg_id=update.effective_user.id,
        code=args[0],
        duration_days=int(args[1]),
        price_etb=float(args[2]),
        price_usd=float(args[3]),
    )
    await update.message.reply_text(f"Updated plan {args[0]}." if plan else "Plan not found.")


async def cmd_manual_intro(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "matchmaking"):
        return
    args = context.args or []
    if len(args) < 2 or not args[0].isdigit() or not args[1].isdigit():
        await update.message.reply_text("Usage: /manual_intro <user_a_id> <user_b_id> [note]")
        return
    ua_id, ub_id = int(args[0]), int(args[1])
    note = " ".join(args[2:]) or "Curated manually by Zodmate Administrator."
    rec_id = db.create_match_recommendation(
        user_a_id=ua_id,
        user_b_id=ub_id,
        source="manual",
        estimated_score=85,
        explanation="Manual administrator matchmaking selection.",
        shared_interests=[],
        purpose_compatibility="Reviewed by administrator",
        incompatibilities="None flagged",
        mutual_like=False,
        suggested_intro=note,
    )
    rec = db.admin_review_recommendation(rec_id, approved=True, admin_tg_id=update.effective_user.id)
    if not rec:
        await update.message.reply_text("Cannot send introduction (blocked, restricted, suspended, or invalid users).")
        return
    await _dispatch_consent_introductions(context, db, rec)
    await update.message.reply_text(f"Consent-based introduction #{rec_id} sent to both users.")


async def cmd_set_admin_role(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "manage_roles"):
        await update.message.reply_text("Restricted to Super Administrator.")
        return
    args = context.args or []
    if len(args) != 2 or not args[0].isdigit():
        await update.message.reply_text(
            f"Usage: /set_admin_role <telegram_id> <{'|'.join(ADMIN_ROLES)}|none>"
        )
        return
    target_tg = int(args[0])
    role_val = None if args[1] == "none" else args[1]
    ok = db.set_admin_role(update.effective_user.id, target_tg, role_val)
    await update.message.reply_text("Admin role updated." if ok else "Invalid role or permission denied.")


async def cmd_suspend(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "moderate"):
        return
    args = context.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text("Usage: /suspend <internal_user_id> <reason>")
        return
    user_id = int(args[0])
    reason = " ".join(args[1:]) or "Moderator suspension"
    target = db.set_user_suspension(
        user_id=user_id,
        suspended=True,
        admin_tg_id=update.effective_user.id,
        reason=reason,
    )
    if not target:
        await update.message.reply_text("User not found.")
        return
    await update.message.reply_text(f"User #{user_id} suspended.")
    try:
        await context.bot.send_message(
            chat_id=target["telegram_id"],
            text=t(target.get("language", "en"), "suspended_notice", reason=reason),
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass


async def cmd_unsuspend(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "moderate"):
        return
    args = context.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text("Usage: /unsuspend <internal_user_id>")
        return
    user_id = int(args[0])
    target = db.set_user_suspension(
        user_id=user_id,
        suspended=False,
        admin_tg_id=update.effective_user.id,
        reason="",
    )
    await update.message.reply_text(f"User #{user_id} reactivated." if target else "User not found.")


async def _dispatch_consent_introductions(
    context: ContextTypes.DEFAULT_TYPE, db: Database, rec: dict
) -> None:
    ua = db.get_user_by_id(rec["user_a_id"])
    ub = db.get_user_by_id(rec["user_b_id"])
    if not ua or not ub:
        return
    for recipient, peer in ((ua, ub), (ub, ua)):
        lang = recipient.get("language", "en")
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "Accept Introduction", callback_data=f"intro:accept:{rec['id']}"
                    ),
                    InlineKeyboardButton(
                        "Decline", callback_data=f"intro:decline:{rec['id']}"
                    ),
                ]
            ]
        )
        try:
            await context.bot.send_message(
                chat_id=recipient["telegram_id"],
                text=t(
                    lang,
                    "intro_proposal",
                    peer_name=peer.get("display_name") or "Member",
                    peer_age=peer.get("age") or 18,
                    peer_city=peer.get("city") or "",
                    purposes=format_purposes(lang, peer.get("purposes") or []),
                    note=rec.get("suggested_intro") or "",
                ),
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        except Exception as exc:
            logger.warning("Could not deliver intro to user %s: %s", recipient["id"], exc)


async def handle_admin_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    tg_id = update.effective_user.id
    if not db.get_admin_role(tg_id):
        await query.answer("Admin access required.", show_alert=True)
        return

    parts = query.data.split(":")
    action = parts[1]

    if action == "stats":
        await query.answer()
        stats = db.get_admin_stats()
        text = (
            "<b>Zodmate Platform Statistics</b>\n"
            f"Total: {stats['total_users']} | Verified: {stats['verified_users']} | VIP: {stats['vip_users']} | Banned: {stats['banned_users']}\n"
            f"Pending Verifications: {stats['pending_verifications']} | Pending Payments: {stats['pending_payments']}\n"
            f"Active 24h: {stats['active_24h']} | Active 7d: {stats['active_7d']}\n"
            f"Dormant (90d+): {stats['dormant_users']} | Suspended: {stats['suspended_users']}\n"
            f"Active Matches: {stats['total_matches']} | Relayed Messages: {stats['relay_messages']}\n"
            f"Open Safety Reports: {stats['open_reports']} (Urgent: {stats['urgent_reports']}) | Appeals: {stats['pending_appeals']}"
        )
        await query.edit_message_text(
            text, reply_markup=_admin_menu_keyboard(db, tg_id), parse_mode=ParseMode.HTML
        )
        return

    if action == "inactivity":
        await query.answer()
        res = db.run_inactivity_maintenance(
            hide_days=settings.inactive_hide_days,
            dormant_days=settings.dormant_days,
        )
        await query.edit_message_text(
            f"Inactivity maintenance completed. Newly dormant accounts: {len(res['newly_dormant_tg_ids'])}",
            reply_markup=_admin_menu_keyboard(db, tg_id),
        )
        return

    if action == "users" and len(parts) == 3:
        await query.answer()
        users = db.list_users_for_admin(status_filter=parts[2], limit=15)
        lines = [
            f"• #{u['id']} {u['display_name'] or 'Unfinished'} ({u['age'] or '-'}) · {u['city'] or '-'} "
            f"| Ver:{u['verification_status']} | VIP:{u['vip_tier']}"
            + (" | BANNED" if u.get("is_permanently_banned") else "")
            for u in users
        ]
        msg = "<b>Registered Users</b>\n" + ("\n".join(lines) if lines else "None.")
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id, text=msg, parse_mode=ParseMode.HTML
            )
        return

    if action == "payments":
        await query.answer()
        pending = db.list_payments(status="pending", limit=8)
        if not pending:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id, text="No pending payments."
                )
            return
        for p in pending:
            kb = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("Verify & Activate VIP", callback_data=f"admin:pay_ok:{p['id']}"),
                        InlineKeyboardButton("Reject", callback_data=f"admin:pay_no:{p['id']}"),
                    ]
                ]
            )
            txt = (
                f"<b>Payment #{p['id']}</b> · User #{p['user_id']} ({p['display_name']})\n"
                f"Plan: {p['plan_code']} · Provider: {p['provider']}\n"
                f"Amount: {p['amount']} {p['currency']} · Ref: <code>{p['provider_ref']}</code>"
            )
            if update.effective_chat:
                if p.get("proof_file_id"):
                    await context.bot.send_photo(
                        chat_id=update.effective_chat.id,
                        photo=p["proof_file_id"],
                        caption=txt,
                        reply_markup=kb,
                        parse_mode=ParseMode.HTML,
                    )
                else:
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=txt,
                        reply_markup=kb,
                        parse_mode=ParseMode.HTML,
                    )
        return

    if action in ("pay_ok", "pay_no") and len(parts) == 3:
        if not db.has_admin_capability(tg_id, "payments"):
            await query.answer("Requires Payment Admin permission.", show_alert=True)
            return
        pay_id = int(parts[2])
        approved = action == "pay_ok"
        user = db.verify_payment_and_activate_vip(
            payment_id=pay_id,
            approved=approved,
            admin_tg_id=tg_id,
            note="Verified by payment admin" if approved else "Payment rejected",
        )
        await query.answer("Payment verified & VIP activated" if approved else "Payment rejected")
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass
        if user:
            try:
                await context.bot.send_message(
                    chat_id=user["telegram_id"],
                    text=(
                        f"Your VIP membership ({user['vip_tier']}) is now active until {user['vip_expires_at']}!"
                        if approved
                        else "Your recent payment submission could not be verified. Contact Admin for assistance."
                    ),
                )
            except Exception:
                pass
        return

    if action == "vip_plans":
        await query.answer()
        plans = db.list_vip_plans(active_only=False)
        lines = [
            f"• <code>{p['code']}</code>: {p['duration_days']}d · {p['price_etb']} ETB / ${p['price_usd']}"
            for p in plans
        ]
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="<b>VIP Plans</b>\n" + "\n".join(lines) + "\n\nUse <code>/set_vip_price &lt;code&gt; &lt;days&gt; &lt;etb&gt; &lt;usd&gt;</code>",
                parse_mode=ParseMode.HTML,
            )
        return

    if action == "support_inbox":
        await query.answer()
        threads = db.get_recent_user_support_threads(limit=10)
        if not threads:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id, text="No user support messages yet."
                )
            return
        lines = [
            f"• User #{th['user_id']} ({th['display_name'] or 'Member'}, {th['age'] or '-'}) · Last: {th['last_at']} -> <code>/reply_user {th['user_id']} ...</code>"
            for th in threads
        ]
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="<b>User-to-Admin Inbox</b>\n" + "\n".join(lines),
                parse_mode=ParseMode.HTML,
            )
        return

    if action == "ai_match_run":
        if not db.has_admin_capability(tg_id, "ai_matchmaking"):
            await query.answer("Permission denied.", show_alert=True)
            return
        await query.answer("Analyzing compatible profiles...")
        recs = generate_ai_match_recommendations(db, max_pairs=3)
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"AI Matchmaking generated {len(recs)} recommendation(s) pending your approval.",
            )
        return

    if action == "ai_match_list":
        await query.answer()
        recs = db.get_pending_recommendations(limit=5)
        if not recs:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="No pending AI/manual recommendations.",
                )
            return
        for r in recs:
            kb = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("Approve & Send Intro", callback_data=f"admin:rec_ok:{r['id']}"),
                        InlineKeyboardButton("Reject", callback_data=f"admin:rec_no:{r['id']}"),
                    ]
                ]
            )
            txt = (
                f"<b>Recommendation #{r['id']}</b> ({r['source'].upper()})\n"
                f"Pair: <b>{r['user_a_name']} ({r['user_a_age']}, {r['user_a_city']})</b> &amp; "
                f"<b>{r['user_b_name']} ({r['user_b_age']}, {r['user_b_city']})</b>\n"
                f"Estimated Score: <b>{r['estimated_score']}%</b> (estimate, not guaranteed)\n"
                f"Mutual Like: {'Yes' if r['mutual_like'] else 'No'}\n"
                f"Purpose Fit: {r['purpose_compatibility']}\n"
                f"Incompatibilities: {r['incompatibilities']}\n"
                f"Explanation: {r['explanation']}"
            )
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=txt,
                    reply_markup=kb,
                    parse_mode=ParseMode.HTML,
                )
        return

    if action in ("rec_ok", "rec_no") and len(parts) == 3:
        rec_id = int(parts[2])
        approved = action == "rec_ok"
        rec = db.admin_review_recommendation(rec_id, approved=approved, admin_tg_id=tg_id)
        if not rec:
            await query.answer("Cannot process recommendation.", show_alert=True)
            return
        await query.answer("Approved & introductions sent" if approved else "Rejected")
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass
        if approved:
            await _dispatch_consent_introductions(context, db, rec)
        return

    if action == "safety_ai":
        await query.answer()
        flags = analyze_safety_flags(db)
        lines = [
            f"• [{f['severity'].upper()}] User #{f['user_id']} ({f['display_name']}): {f['reason']} -> <i>{f['suggested_action']}</i>"
            for f in flags
        ]
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="<b>AI Advisory Safety Flags</b> (Admin decision required)\n"
                + ("\n".join(lines) if lines else "No elevated safety flags detected."),
                parse_mode=ParseMode.HTML,
            )
        return

    if action == "rules":
        await query.answer()
        ps = db.get_platform_settings()
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        f"Toggle VIP Priority Boost (now: {ps.get('allow_vip_priority_boost', '1')})",
                        callback_data="admin:toggle_vip_boost",
                    )
                ],
                [
                    InlineKeyboardButton(
                        "Open Media & Verification Controls",
                        callback_data="admin:media_controls",
                    )
                ],
            ]
        )
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="<b>Discovery &amp; Matching Rules</b>\n"
                f"• Require verification for discovery: {ps.get('require_verified_for_discovery')}\n"
                f"• Registration photo mode: {ps.get('onboarding_photo_mode', 'required')}\n"
                f"• Registration verification mode: {ps.get('onboarding_verification_mode', 'video')}\n"
                f"• Match contact mode: {ps.get('match_contact_mode', 'consent')}\n"
                f"• VIP ranking boost: {ps.get('allow_vip_priority_boost')}\n"
                f"• Evidence retention days: {ps.get('evidence_retention_days')}\n"
                f"• Inactive hide days: {ps.get('inactive_hide_days')} · Dormant days: {ps.get('dormant_days')}",
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        return

    if action == "toggle_vip_boost":
        ps = db.get_platform_settings()
        nxt = "0" if ps.get("allow_vip_priority_boost", "1") == "1" else "1"
        db.set_platform_setting(tg_id, "allow_vip_priority_boost", nxt)
        await query.answer(f"VIP boost set to {nxt}")
        return

    if action in (
        "media_controls",
        "toggle_req_ver",
        "purge_ver_media",
        "cycle_match_contact",
    ) or action in (
        "set_ver_mode",
        "set_photo_mode",
    ):
        if not db.has_admin_capability(tg_id, "settings"):
            await query.answer("Permission denied.", show_alert=True)
            return

        notice = ""
        if action == "set_ver_mode" and len(parts) == 3 and parts[2] in ("video", "photo", "off"):
            db.set_platform_setting(tg_id, "onboarding_verification_mode", parts[2])
            notice = f"Verification input set to: {parts[2].upper()}"
        elif action == "set_photo_mode" and len(parts) == 3 and parts[2] in ("required", "optional", "off"):
            db.set_platform_setting(tg_id, "onboarding_photo_mode", parts[2])
            notice = f"Registration photo set to: {parts[2].upper()}"
        elif action == "toggle_req_ver":
            ps_cur = db.get_platform_settings()
            nxt = "0" if ps_cur.get("require_verified_for_discovery", "1") == "1" else "1"
            db.set_platform_setting(tg_id, "require_verified_for_discovery", nxt)
            notice = "Discovery verification gate: " + ("STRICT (ON)" if nxt == "1" else "BYPASSED (OFF)")
        elif action == "cycle_match_contact":
            ps_cur = db.get_platform_settings()
            order = ("consent", "direct", "relay_only")
            cur_mode = ps_cur.get("match_contact_mode", "consent")
            nxt = order[(order.index(cur_mode) + 1) % len(order)] if cur_mode in order else "consent"
            db.set_platform_setting(tg_id, "match_contact_mode", nxt)
            notice = f"Match contact mode: {nxt.upper()}"
        elif action == "purge_ver_media":
            purged = db.purge_completed_verification_media(tg_id)
            notice = f"Purged {purged} reviewed verification reference(s)."

        await query.answer(notice or "Media & Verification Controls")
        ps = db.get_platform_settings()
        mstats = db.get_media_storage_stats()
        ver_mode = ps.get("onboarding_verification_mode", "video")
        photo_mode = ps.get("onboarding_photo_mode", "required")
        req_ver = ps.get("require_verified_for_discovery", "1")
        contact_mode = ps.get("match_contact_mode", "consent")
        contact_labels = {
            "consent": "Consent Share (Button)",
            "direct": "Direct TG Link (Auto)",
            "relay_only": "Relay Only (Strict)",
        }

        panel_text = (
            "<b>Media &amp; Verification Load Controls</b>\n"
            "Control photo and video uploads during user registration (useful during heavy traffic/crashes):\n\n"
            f"• <b>Verification Upload:</b> <code>{ver_mode}</code>\n"
            f"• <b>Profile Photo Upload:</b> <code>{photo_mode}</code>\n"
            f"• <b>Discovery Approval Lock:</b> <code>{'ON (Strict)' if req_ver == '1' else 'OFF (Fast Access)'}</code>\n"
            f"• <b>Match Contact Link:</b> <code>{contact_labels.get(contact_mode, contact_mode)}</code>\n\n"
            f"<b>Stored Telegram File IDs:</b> {mstats['photo_refs']} photo ref(s) · "
            f"{mstats['video_refs']} video ref(s) ({mstats['purgeable_video_refs']} reviewed &amp; purgeable)\n"
            "<i>Note: Telegram stores the raw media files on Telegram's cloud; SQLite stores lightweight file_id strings only. "
            "Use /clear_media &lt;user_id&gt; to wipe a single account's media refs.</i>"
        )
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        ("✅ " if ver_mode == "video" else "") + "Verif: Video (5s)",
                        callback_data="admin:set_ver_mode:video",
                    ),
                    InlineKeyboardButton(
                        ("✅ " if ver_mode == "photo" else "") + "Verif: Photo Only",
                        callback_data="admin:set_ver_mode:photo",
                    ),
                    InlineKeyboardButton(
                        ("✅ " if ver_mode == "off" else "") + "Verif: OFF",
                        callback_data="admin:set_ver_mode:off",
                    ),
                ],
                [
                    InlineKeyboardButton(
                        ("✅ " if photo_mode == "required" else "") + "Photo: Required",
                        callback_data="admin:set_photo_mode:required",
                    ),
                    InlineKeyboardButton(
                        ("✅ " if photo_mode == "optional" else "") + "Photo: Optional",
                        callback_data="admin:set_photo_mode:optional",
                    ),
                    InlineKeyboardButton(
                        ("✅ " if photo_mode == "off" else "") + "Photo: OFF",
                        callback_data="admin:set_photo_mode:off",
                    ),
                ],
                [
                    InlineKeyboardButton(
                        f"Discovery Lock: {'ON (Require Approval)' if req_ver == '1' else 'OFF (Allow Unverified)'}",
                        callback_data="admin:toggle_req_ver",
                    )
                ],
                [
                    InlineKeyboardButton(
                        f"Match Contact: {contact_labels.get(contact_mode, contact_mode)}",
                        callback_data="admin:cycle_match_contact",
                    )
                ],
                [
                    InlineKeyboardButton(
                        f"Purge Reviewed Video Refs ({mstats['purgeable_video_refs']})",
                        callback_data="admin:purge_ver_media",
                    )
                ],
            ]
        )
        if action == "media_controls" and update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=panel_text,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        elif query.message:
            try:
                await query.edit_message_text(
                    text=panel_text, reply_markup=kb, parse_mode=ParseMode.HTML
                )
            except Exception:
                pass
        return

    if action == "audit":
        await query.answer()
        logs = db.get_audit_logs(limit=12)
        lines = [
            f"• [{l['created_at']}] {l['actor_role'] or '-'} ({l['actor_tg_id']}) -> <b>{l['action']}</b> "
            f"target:#{l['target_user_id'] or '-'} ({l['previous_status'] or '-'} -> {l['new_status'] or '-'}) {l['reason'] or ''}"
            for l in logs
        ]
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="<b>Administrative Audit Logs</b>\n" + ("\n".join(lines) if lines else "Empty."),
                parse_mode=ParseMode.HTML,
            )
        return

    if action == "roles":
        await query.answer()
        roles = db.list_admin_roles()
        lines = [f"• TG <code>{r['telegram_id']}</code> -> <b>{r['role']}</b>" for r in roles]
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="<b>Configured Admin Roles</b>\n"
                + ("\n".join(lines) if lines else "Env super admins only.")
                + "\n\nUpdate with <code>/set_admin_role &lt;tg_id&gt; &lt;role|none&gt;</code>",
                parse_mode=ParseMode.HTML,
            )
        return

    if action == "verifications":
        await query.answer()
        pending = db.get_pending_verifications(limit=5)
        if not pending:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="No pending video selfie verifications.",
                )
            return
        for item in pending:
            kb = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "Approve", callback_data=f"admin:ver_approve:{item['id']}"
                        ),
                        InlineKeyboardButton(
                            "Reject", callback_data=f"admin:ver_reject:{item['id']}"
                        ),
                    ]
                ]
            )
            caption = (
                f"<b>Verification #{item['id']}</b> (User ID: <code>{item['user_id']}</code>)\n"
                f"{item['display_name']} ({item['age']}) · {item['city']}\n"
                f"Duration: {item['duration_seconds']}s · Auto check: {item['auto_check_reason']}"
            )
            if update.effective_chat:
                if not item["video_file_id"]:
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=caption + "\n<i>(Media reference cleared)</i>",
                        reply_markup=kb,
                        parse_mode=ParseMode.HTML,
                    )
                elif not item["is_video_note"] and item["duration_seconds"] == 0:
                    await context.bot.send_photo(
                        chat_id=update.effective_chat.id,
                        photo=item["video_file_id"],
                        caption=caption,
                        reply_markup=kb,
                        parse_mode=ParseMode.HTML,
                    )
                elif item["is_video_note"]:
                    await context.bot.send_video_note(
                        chat_id=update.effective_chat.id, video_note=item["video_file_id"]
                    )
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=caption,
                        reply_markup=kb,
                        parse_mode=ParseMode.HTML,
                    )
                else:
                    await context.bot.send_video(
                        chat_id=update.effective_chat.id,
                        video=item["video_file_id"],
                        caption=caption,
                        reply_markup=kb,
                        parse_mode=ParseMode.HTML,
                    )
        return

    if action in ("ver_approve", "ver_reject") and len(parts) == 3:
        if not db.has_admin_capability(tg_id, "verify"):
            await query.answer("Permission denied.", show_alert=True)
            return
        ver_id = int(parts[2])
        approved = action == "ver_approve"
        note = "Approved by moderator" if approved else "Video unclear or does not match profile photo"
        user = db.review_verification(
            verification_id=ver_id,
            approved=approved,
            admin_tg_id=tg_id,
            note=note,
        )
        if not user:
            await query.answer("Verification record not found.", show_alert=True)
            return
        await query.answer("Approved" if approved else "Rejected")
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass
        u_lang = user.get("language", "en")
        notify_text = (
            t(u_lang, "verification_approved_dm")
            if approved
            else t(u_lang, "verification_rejected_dm", reason=note)
        )
        try:
            await context.bot.send_message(
                chat_id=user["telegram_id"], text=notify_text, parse_mode=ParseMode.HTML
            )
        except Exception as exc:
            logger.warning("Failed notifying user verification result: %s", exc)
        return


(
    STATE_ANN_MODE,
    STATE_ANN_SINGLE,
    STATE_ANN_SELECTED,
    STATE_ANN_FILTER,
    STATE_ANN_CITY,
    STATE_ANN_MESSAGE,
    STATE_ANN_CONFIRM,
) = range(980, 987)


def _ann_mode_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("1. All Active Users", callback_data="ann_mode:all")],
            [InlineKeyboardButton("2. Single User", callback_data="ann_mode:single")],
            [InlineKeyboardButton("3. Selected Users (Multi-Pick)", callback_data="ann_mode:selected")],
            [InlineKeyboardButton("4. Filtered Users (Lang/VIP/City/Verified)", callback_data="ann_mode:filtered")],
            [InlineKeyboardButton("Cancel", callback_data="ann_cancel")],
        ]
    )


def _ann_selected_keyboard(users: List[Dict[str, Any]], picked: List[int]) -> InlineKeyboardMarkup:
    rows = []
    for u in users[:12]:
        mark = "✅ " if u["id"] in picked else "⬜ "
        rows.append(
            [
                InlineKeyboardButton(
                    f"{mark}#{u['id']} {u['display_name'] or 'User'} ({u['language']}, {u['city'] or '-'})",
                    callback_data=f"ann_pick:{u['id']}",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(f"Confirm ({len(picked)} selected)", callback_data="ann_pick_done"),
            InlineKeyboardButton("Cancel", callback_data="ann_cancel"),
        ]
    )
    return InlineKeyboardMarkup(rows)


def _ann_filter_keyboard(db: Database, flt: Dict[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    matched = db.select_announcement_recipients(mode="filtered", filters=flt)
    lang = flt.get("language", "all")
    tier = "VIP" if flt.get("vip_only") else ("Free" if flt.get("free_only") else "Any")
    ver = flt.get("verification_status", "all")
    gender = flt.get("gender", "all")
    city = flt.get("city") or "Any"
    text = (
        "<b>Announcement Audience Filters</b>\n"
        f"• Language: <b>{LANGUAGE_NAMES.get(lang, 'All')}</b>\n"
        f"• Membership: <b>{tier}</b>\n"
        f"• Verification: <b>{ver}</b>\n"
        f"• Gender: <b>{gender}</b>\n"
        f"• City: <b>{city}</b>\n\n"
        f"Live matching recipients: <b>{len(matched)}</b>"
    )
    kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Lang: Any", callback_data="ann_f:lang:all"),
                InlineKeyboardButton("EN", callback_data="ann_f:lang:en"),
                InlineKeyboardButton("AM", callback_data="ann_f:lang:am"),
                InlineKeyboardButton("ES", callback_data="ann_f:lang:es"),
            ],
            [
                InlineKeyboardButton("AR", callback_data="ann_f:lang:ar"),
                InlineKeyboardButton("ZH", callback_data="ann_f:lang:zh"),
                InlineKeyboardButton("FR", callback_data="ann_f:lang:fr"),
            ],
            [
                InlineKeyboardButton("Tier: Any", callback_data="ann_f:tier:all"),
                InlineKeyboardButton("VIP Only", callback_data="ann_f:tier:vip"),
                InlineKeyboardButton("Free Only", callback_data="ann_f:tier:free"),
            ],
            [
                InlineKeyboardButton("Ver: Any", callback_data="ann_f:ver:all"),
                InlineKeyboardButton("Approved", callback_data="ann_f:ver:approved"),
                InlineKeyboardButton("Pending", callback_data="ann_f:ver:pending"),
            ],
            [
                InlineKeyboardButton("Gender: Any", callback_data="ann_f:gender:all"),
                InlineKeyboardButton("Woman", callback_data="ann_f:gender:woman"),
                InlineKeyboardButton("Man", callback_data="ann_f:gender:man"),
            ],
            [
                InlineKeyboardButton("Filter by City...", callback_data="ann_f_city"),
                InlineKeyboardButton(f"Next ({len(matched)} users)", callback_data="ann_f_done"),
            ],
            [InlineKeyboardButton("Cancel", callback_data="ann_cancel")],
        ]
    )
    return text, kb


async def start_announcement_wizard(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    db: Database = context.bot_data["db"]
    tg_user = update.effective_user
    if not tg_user or not db.has_admin_capability(tg_user.id, "announce"):
        if update.callback_query:
            await update.callback_query.answer("Requires announce privilege.", show_alert=True)
        return ConversationHandler.END
    if update.callback_query:
        await update.callback_query.answer()
    context.user_data["ann_draft"] = {
        "mode": "all",
        "single_id": None,
        "selected_ids": [],
        "filters": {},
        "message": "",
    }
    msg = "<b>Send Admin Announcement</b>\nChoose who should receive this announcement:"
    if update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=msg,
            reply_markup=_ann_mode_keyboard(),
            parse_mode=ParseMode.HTML,
        )
    return STATE_ANN_MODE


async def on_ann_mode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await query.answer()
    mode = query.data.split(":", 1)[1]
    db: Database = context.bot_data["db"]
    draft = context.user_data.setdefault("ann_draft", {})
    draft["mode"] = mode

    if mode == "all":
        recipients = db.select_announcement_recipients(mode="all")
        await query.edit_message_text(
            f"<b>Target: All Active Users ({len(recipients)} eligible)</b>\n"
            "Type the announcement message to send (or /cancel):",
            parse_mode=ParseMode.HTML,
        )
        return STATE_ANN_MESSAGE

    if mode == "single":
        users = db.select_announcement_recipients(mode="all", limit=10)
        rows = [
            [
                InlineKeyboardButton(
                    f"#{u['id']} {u['display_name'] or 'User'} ({u['language']}, {u['city'] or '-'})",
                    callback_data=f"ann_one:{u['id']}",
                )
            ]
            for u in users
        ]
        rows.append([InlineKeyboardButton("Cancel", callback_data="ann_cancel")])
        await query.edit_message_text(
            "<b>Target: Single User</b>\nTap a user below or send their internal User ID:",
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode=ParseMode.HTML,
        )
        return STATE_ANN_SINGLE

    if mode == "selected":
        users = db.select_announcement_recipients(mode="all", limit=12)
        draft["selected_ids"] = []
        await query.edit_message_text(
            "<b>Target: Selected Users</b>\nTap users to toggle selection (or send comma-separated IDs like <code>12,18</code>):",
            reply_markup=_ann_selected_keyboard(users, []),
            parse_mode=ParseMode.HTML,
        )
        return STATE_ANN_SELECTED

    if mode == "filtered":
        draft["filters"] = {}
        txt, kb = _ann_filter_keyboard(db, {})
        await query.edit_message_text(txt, reply_markup=kb, parse_mode=ParseMode.HTML)
        return STATE_ANN_FILTER

    return ConversationHandler.END


async def on_ann_single_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    draft = context.user_data.setdefault("ann_draft", {})
    if update.callback_query and update.callback_query.data:
        await update.callback_query.answer()
        uid = int(update.callback_query.data.split(":", 1)[1])
        draft["single_id"] = uid
        await update.callback_query.edit_message_text(
            f"<b>Target: User #{uid}</b>\nType the announcement message to send:",
            parse_mode=ParseMode.HTML,
        )
        return STATE_ANN_MESSAGE
    if update.message and update.message.text:
        raw = update.message.text.strip()
        if not raw.isdigit() or not db.select_announcement_recipients(mode="single", user_id=int(raw)):
            await update.message.reply_text("User not found or ineligible. Enter a valid numeric User ID:")
            return STATE_ANN_SINGLE
        draft["single_id"] = int(raw)
        await update.message.reply_text(
            f"<b>Target: User #{raw}</b>\nType the announcement message to send:",
            parse_mode=ParseMode.HTML,
        )
        return STATE_ANN_MESSAGE
    return STATE_ANN_SINGLE


async def on_ann_selected_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    db: Database = context.bot_data["db"]
    draft = context.user_data.setdefault("ann_draft", {})
    picked: List[int] = list(draft.get("selected_ids") or [])

    if update.callback_query and update.callback_query.data:
        data = update.callback_query.data
        if data == "ann_pick_done":
            if not picked:
                await update.callback_query.answer("Select at least one user.", show_alert=True)
                return STATE_ANN_SELECTED
            await update.callback_query.answer()
            await update.callback_query.edit_message_text(
                f"<b>Target: {len(picked)} Selected User(s)</b>\nType the announcement message to send:",
                parse_mode=ParseMode.HTML,
            )
            return STATE_ANN_MESSAGE

        uid = int(data.split(":", 1)[1])
        if uid in picked:
            picked.remove(uid)
        else:
            picked.append(uid)
        draft["selected_ids"] = picked
        await update.callback_query.answer()
        users = db.select_announcement_recipients(mode="all", limit=12)
        await update.callback_query.edit_message_reply_markup(
            reply_markup=_ann_selected_keyboard(users, picked)
        )
        return STATE_ANN_SELECTED

    if update.message and update.message.text:
        ids = [int(p.strip()) for p in update.message.text.split(",") if p.strip().isdigit()]
        eligible = db.select_announcement_recipients(mode="selected", user_ids=ids)
        if not eligible:
            await update.message.reply_text("No eligible users matched those IDs. Try again:")
            return STATE_ANN_SELECTED
        draft["selected_ids"] = [u["id"] for u in eligible]
        await update.message.reply_text(
            f"<b>Target: {len(eligible)} Selected User(s)</b>\nType the announcement message to send:",
            parse_mode=ParseMode.HTML,
        )
        return STATE_ANN_MESSAGE

    return STATE_ANN_SELECTED


async def on_ann_filter_cb(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not query.data:
        return STATE_ANN_FILTER
    db: Database = context.bot_data["db"]
    draft = context.user_data.setdefault("ann_draft", {})
    flt: Dict[str, Any] = dict(draft.get("filters") or {})

    if query.data == "ann_f_city":
        await query.answer()
        await query.edit_message_text("Enter city filter text (or type <code>any</code> to clear):", parse_mode=ParseMode.HTML)
        return STATE_ANN_CITY

    if query.data == "ann_f_done":
        matched = db.select_announcement_recipients(mode="filtered", filters=flt)
        if not matched:
            await query.answer("0 users match these filters.", show_alert=True)
            return STATE_ANN_FILTER
        await query.answer()
        await query.edit_message_text(
            f"<b>Target: {len(matched)} Filtered User(s)</b>\nType the announcement message to send:",
            parse_mode=ParseMode.HTML,
        )
        return STATE_ANN_MESSAGE

    _, field, val = query.data.split(":", 2)
    if field == "lang":
        if val == "all":
            flt.pop("language", None)
        else:
            flt["language"] = val
    elif field == "tier":
        flt.pop("vip_only", None)
        flt.pop("free_only", None)
        if val == "vip":
            flt["vip_only"] = True
        elif val == "free":
            flt["free_only"] = True
    elif field == "ver":
        if val == "all":
            flt.pop("verification_status", None)
        else:
            flt["verification_status"] = val
    elif field == "gender":
        if val == "all":
            flt.pop("gender", None)
        else:
            flt["gender"] = val

    draft["filters"] = flt
    await query.answer()
    txt, kb = _ann_filter_keyboard(db, flt)
    await query.edit_message_text(txt, reply_markup=kb, parse_mode=ParseMode.HTML)
    return STATE_ANN_FILTER


async def on_ann_city_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return STATE_ANN_CITY
    db: Database = context.bot_data["db"]
    draft = context.user_data.setdefault("ann_draft", {})
    flt: Dict[str, Any] = dict(draft.get("filters") or {})
    city = update.message.text.strip()
    if city.lower() in ("any", "clear", "-"):
        flt.pop("city", None)
    else:
        flt["city"] = city
    draft["filters"] = flt
    txt, kb = _ann_filter_keyboard(db, flt)
    await update.message.reply_text(txt, reply_markup=kb, parse_mode=ParseMode.HTML)
    return STATE_ANN_FILTER


async def on_ann_message_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return STATE_ANN_MESSAGE
    db: Database = context.bot_data["db"]
    draft = context.user_data.setdefault("ann_draft", {})
    msg_text = update.message.text.strip()
    if len(msg_text) < 3:
        await update.message.reply_text("Announcement message is too short. Please enter at least 3 characters:")
        return STATE_ANN_MESSAGE
    draft["message"] = msg_text
    mode = draft.get("mode", "all")
    recipients = db.select_announcement_recipients(
        mode=mode,
        user_id=draft.get("single_id"),
        user_ids=draft.get("selected_ids"),
        filters=draft.get("filters"),
    )
    kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(f"Confirm & Send ({len(recipients)})", callback_data="ann_send"),
                InlineKeyboardButton("Cancel", callback_data="ann_cancel"),
            ]
        ]
    )
    await update.message.reply_text(
        f"<b>Confirm Announcement</b>\nMode: <code>{mode}</code> · Recipients: <b>{len(recipients)}</b>\n\n{msg_text}",
        reply_markup=kb,
        parse_mode=ParseMode.HTML,
    )
    return STATE_ANN_CONFIRM


async def on_ann_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not update.effective_user:
        return ConversationHandler.END
    await query.answer()
    db: Database = context.bot_data["db"]
    draft = context.user_data.pop("ann_draft", None) or {}
    mode = draft.get("mode", "all")
    recipients = db.select_announcement_recipients(
        mode=mode,
        user_id=draft.get("single_id"),
        user_ids=draft.get("selected_ids"),
        filters=draft.get("filters"),
    )
    summary = (
        f"User #{draft.get('single_id')}"
        if mode == "single"
        else (
            f"Selected ({len(recipients)})"
            if mode == "selected"
            else (str(draft.get("filters")) if mode == "filtered" else "All active users")
        )
    )
    sent = await _deliver_announcement(
        context, db, update.effective_user.id, mode, summary, draft.get("message", ""), recipients
    )
    await query.edit_message_text(
        f"Announcement delivered to <b>{sent}/{len(recipients)}</b> user(s) (mode: <code>{mode}</code>).",
        parse_mode=ParseMode.HTML,
    )
    return ConversationHandler.END


async def on_ann_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("ann_draft", None)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("Announcement cancelled.")
    elif update.message:
        await update.message.reply_text("Announcement cancelled.")
    return ConversationHandler.END


def build_announcement_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(start_announcement_wizard, pattern=r"^ann:start$")],
        states={
            STATE_ANN_MODE: [
                CallbackQueryHandler(on_ann_mode, pattern=r"^ann_mode:(all|single|selected|filtered)$")
            ],
            STATE_ANN_SINGLE: [
                CallbackQueryHandler(on_ann_single_pick, pattern=r"^ann_one:\d+$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, on_ann_single_pick),
            ],
            STATE_ANN_SELECTED: [
                CallbackQueryHandler(on_ann_selected_pick, pattern=r"^(ann_pick:\d+|ann_pick_done)$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, on_ann_selected_pick),
            ],
            STATE_ANN_FILTER: [
                CallbackQueryHandler(on_ann_filter_cb, pattern=r"^(ann_f:.+|ann_f_city|ann_f_done)$")
            ],
            STATE_ANN_CITY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, on_ann_city_text)
            ],
            STATE_ANN_MESSAGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, on_ann_message_text)
            ],
            STATE_ANN_CONFIRM: [
                CallbackQueryHandler(on_ann_confirm, pattern=r"^ann_send$")
            ],
        },
        fallbacks=[
            CallbackQueryHandler(on_ann_cancel, pattern=r"^ann_cancel$"),
            CommandHandler("cancel", on_ann_cancel),
        ],
        allow_reentry=True,
    )
