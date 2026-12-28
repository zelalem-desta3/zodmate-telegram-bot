"""Section 25F: Zodmate Safety & Reports Dashboard, Evidence Viewer, Investigations, Appeals, and Permanent Bans."""

from __future__ import annotations

import io
import json
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from database import Database
from i18n import t

logger = logging.getLogger("zodmate.safety_admin")


def _safety_dashboard_kb(can_ban: bool) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton("Urgent Queue", callback_data="safety:queue:urgent"),
            InlineKeyboardButton("High Priority", callback_data="safety:queue:high"),
            InlineKeyboardButton("All Open", callback_data="safety:queue:all"),
        ],
        [
            InlineKeyboardButton("Pending Appeals", callback_data="safety:appeals"),
            InlineKeyboardButton("Purge Expired Closed Evidence", callback_data="safety:purge"),
        ],
        [InlineKeyboardButton("Back to Admin Console", callback_data="admin:stats")],
    ]
    return InlineKeyboardMarkup(rows)


async def cmd_safety(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    tg_id = update.effective_user.id
    if not db.has_admin_capability(tg_id, "safety"):
        await update.message.reply_text("Access denied (requires safety_admin, moderator, admin, or super_admin).")
        return

    stats = db.get_admin_stats()
    can_ban = db.has_admin_capability(tg_id, "permanent_ban")
    text = (
        "<b>Zodmate Safety &amp; Reports Dashboard</b>\n\n"
        f"Urgent Reports: <b>{stats['urgent_reports']}</b> · Total Open: <b>{stats['open_reports']}</b>\n"
        f"Pending Appeals: <b>{stats['pending_appeals']}</b> · Permanently Banned: <b>{stats['banned_users']}</b>\n\n"
        "<b>Safety Commands:</b>\n"
        "<code>/safety_search &lt;report_ref_or_user_id&gt;</code> — Search reports\n"
        "<code>/safety_note &lt;report_id&gt; &lt;note&gt;</code> — Add confidential investigation note\n"
        "<code>/safety_assign &lt;report_id&gt; &lt;admin_tg_id&gt;</code> — Assign case\n"
        "<code>/confirm_ban &lt;user_id&gt; &lt;report_id_or_0&gt; &lt;written_reason&gt;</code> — Permanent Ban (Super Admin)"
    )
    await update.message.reply_text(
        text, reply_markup=_safety_dashboard_kb(can_ban), parse_mode=ParseMode.HTML
    )


async def cmd_safety_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "safety"):
        return
    q = " ".join(context.args or []).strip()
    items = db.get_safety_queue(status_filter="all", search=q, limit=8)
    if not items:
        await update.message.reply_text("No matching safety reports found.")
        return
    for rep in items:
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton(f"Inspect {rep['report_ref']}", callback_data=f"safety:inspect:{rep['id']}")]]
        )
        await update.message.reply_text(
            f"[{rep['severity'].upper()}] <b>{rep['report_ref']}</b> ({rep['status']})\n"
            f"Category: <code>{rep['category']}</code> · Target: #{rep['reported_id']} ({rep['reported_name']}) · Evidence: {rep['evidence_count']}",
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )


async def cmd_safety_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "safety"):
        return
    args = context.args or []
    if len(args) < 2 or not args[0].isdigit():
        await update.message.reply_text("Usage: /safety_note <report_id> <confidential note>")
        return
    updated = db.update_investigation_status(
        report_id=int(args[0]),
        actor_tg_id=update.effective_user.id,
        note_append=" ".join(args[1:]),
    )
    await update.message.reply_text(
        f"Note added to {updated['report_ref']}." if updated else "Report not found."
    )


async def cmd_safety_assign(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    if not db.has_admin_capability(update.effective_user.id, "safety"):
        return
    args = context.args or []
    if len(args) != 2 or not args[0].isdigit() or not args[1].isdigit():
        await update.message.reply_text("Usage: /safety_assign <report_id> <moderator_tg_id>")
        return
    updated = db.assign_report_case(int(args[0]), update.effective_user.id, int(args[1]))
    await update.message.reply_text(
        f"Case {updated['report_ref']} assigned to TG {args[1]}." if updated else "Report not found."
    )


async def cmd_confirm_ban(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    if not update.effective_user or not update.message:
        return
    tg_id = update.effective_user.id
    if not db.has_admin_capability(tg_id, "permanent_ban"):
        await update.message.reply_text("Restricted to Super Administrator (permanent_ban privilege required).")
        return
    args = context.args or []
    if len(args) < 3 or not args[0].isdigit() or not args[1].isdigit():
        await update.message.reply_text(
            "Usage: /confirm_ban <target_user_id> <report_id_or_0> <mandatory written reason>"
        )
        return
    target_id = int(args[0])
    rep_id = int(args[1]) or None
    reason = " ".join(args[2:]).strip()
    ok, msg, banned_user = db.apply_safety_enforcement(
        actor_tg_id=tg_id,
        target_user_id=target_id,
        action="permanent_ban",
        reason=reason,
        report_id=rep_id,
        suppress_notification=False,
    )
    if not ok or not banned_user:
        await update.message.reply_text(f"Permanent ban failed: {msg}")
        return
    await update.message.reply_text(
        f"User #{target_id} permanently banned and blocked from re-registration."
    )
    try:
        await context.bot.send_message(
            chat_id=banned_user["telegram_id"],
            text=t(banned_user.get("language", "en"), "banned_notice", reason=reason),
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass


async def handle_safety_admin_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not query or not query.data or not update.effective_user:
        return
    db: Database = context.bot_data["db"]
    tg_id = update.effective_user.id
    if not db.has_admin_capability(tg_id, "safety"):
        await query.answer("Safety admin permission required.", show_alert=True)
        return

    parts = query.data.split(":")
    action = parts[1]
    can_ban = db.has_admin_capability(tg_id, "permanent_ban")

    if action == "dash":
        await query.answer()
        stats = db.get_admin_stats()
        await query.edit_message_text(
            f"<b>Zodmate Safety &amp; Reports Dashboard</b>\n"
            f"Urgent: <b>{stats['urgent_reports']}</b> · Open: <b>{stats['open_reports']}</b> · "
            f"Appeals: <b>{stats['pending_appeals']}</b> · Banned: <b>{stats['banned_users']}</b>",
            reply_markup=_safety_dashboard_kb(can_ban),
            parse_mode=ParseMode.HTML,
        )
        return

    if action == "queue" and len(parts) == 3:
        await query.answer()
        sev = None if parts[2] == "all" else parts[2]
        items = db.get_safety_queue(severity_filter=sev, status_filter="open_only", limit=6)
        if not items:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id, text="No reports in this safety queue."
                )
            return
        for rep in items:
            kb = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            f"Open Investigation {rep['report_ref']}",
                            callback_data=f"safety:inspect:{rep['id']}",
                        )
                    ]
                ]
            )
            txt = (
                f"<b>[{rep['severity'].upper()}] {rep['report_ref']}</b>\n"
                f"Category: <code>{rep['category']}</code> · Status: {rep['status']}\n"
                f"Reported: #{rep['reported_id']} ({rep['reported_name']}, {rep['reported_age']})\n"
                f"Reporter: #{rep['reporter_id']} · Evidence: {rep['evidence_count']} item(s)"
            )
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=txt,
                    reply_markup=kb,
                    parse_mode=ParseMode.HTML,
                )
        return

    if action == "inspect" and len(parts) == 3:
        await query.answer()
        rep_id = int(parts[2])
        rep = db.get_report_detail(rep_id)
        if not rep:
            return
        rows = [
            [
                InlineKeyboardButton(f"View Evidence ({rep_id})", callback_data=f"safety:ev:{rep_id}"),
                InlineKeyboardButton("View Relay Logs", callback_data=f"safety:logs:{rep_id}"),
            ],
            [
                InlineKeyboardButton("Mark Under Investigation", callback_data=f"safety:st:{rep_id}:under_investigation"),
                InlineKeyboardButton("Close Unsubstantiated", callback_data=f"safety:st:{rep_id}:unsubstantiated"),
            ],
            [
                InlineKeyboardButton("Warn User", callback_data=f"safety:act:{rep_id}:warn"),
                InlineKeyboardButton("Restrict Discovery", callback_data=f"safety:act:{rep_id}:restrict_discovery"),
            ],
            [
                InlineKeyboardButton("Suspend Account", callback_data=f"safety:act:{rep_id}:suspend"),
                InlineKeyboardButton("Require Verification", callback_data=f"safety:act:{rep_id}:require_verification"),
            ],
            [
                InlineKeyboardButton("Revoke VIP", callback_data=f"safety:act:{rep_id}:revoke_vip"),
                InlineKeyboardButton("Escalate to Super Admin", callback_data=f"safety:escalate:{rep_id}"),
            ],
            [
                InlineKeyboardButton("Export Case JSON", callback_data=f"safety:export:{rep_id}"),
            ],
        ]
        if can_ban:
            rows.append(
                [
                    InlineKeyboardButton(
                        "Permanently Ban User (Confirmation Required)",
                        callback_data=f"safety:ban_ask:{rep_id}",
                    )
                ]
            )
        txt = (
            f"<b>Investigation {rep['report_ref']}</b> (ID #{rep['id']})\n"
            f"Severity: <b>{rep['severity'].upper()}</b> · Status: <b>{rep['status']}</b>\n"
            f"Category: <code>{rep['category']}</code> · Underage Flag: {bool(rep['is_underage_flag'])}\n"
            f"Reported User: #{rep['reported_id']} ({rep['reported_name']}, {rep['reported_age']}, {rep['reported_city']})\n"
            f"Reporter ID: #{rep['reporter_id']} (confidential) · Prior Reports on Target: {rep['prior_reports_count']}\n"
            f"Assigned TG: {rep['assigned_to_tg_id'] or 'Unassigned'} · Escalated: {bool(rep['escalated_to_super_admin'])}\n\n"
            f"<b>Report Description (Allegation Pending Review):</b>\n{rep['reason']}\n\n"
            f"<b>Confidential Notes:</b>\n{rep['investigation_notes'] or 'None yet.'}\n\n"
            f"Add note: <code>/safety_note {rep['id']} &lt;note&gt;</code>"
        )
        if update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=txt,
                reply_markup=InlineKeyboardMarkup(rows),
                parse_mode=ParseMode.HTML,
            )
        return

    if action == "ev" and len(parts) == 3:
        rep_id = int(parts[2])
        rep = db.get_report_detail(rep_id)
        items = db.get_report_evidence_for_admin(tg_id, rep_id)
        await query.answer("Evidence access logged to audit trail")
        if not items or not update.effective_chat:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="No evidence attachments stored for this report.",
                )
            return
        # Protect suspected minor/CSAM material from automatic media redistribution
        if rep and rep.get("is_underage_flag"):
            summary = "\n".join(
                f"• EV-{it['id']} [{it['evidence_type']}] created {it['created_at']} (media suppressed on underage safety hold; text: {it['text_content'] or '-'})"
                for it in items
            )
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"<b>Restricted Underage Case Evidence ({rep['report_ref']})</b>\n{summary}",
                parse_mode=ParseMode.HTML,
            )
            return
        for it in items:
            etype = it["evidence_type"]
            cap = f"Evidence EV-{it['id']} ({etype}) · {it['created_at']}\n{it['text_content'] or ''}".strip()
            fid = it.get("file_id")
            if etype == "photo" and fid:
                await context.bot.send_photo(chat_id=update.effective_chat.id, photo=fid, caption=cap)
            elif etype == "video" and fid:
                await context.bot.send_video(chat_id=update.effective_chat.id, video=fid, caption=cap)
            elif etype == "video_note" and fid:
                await context.bot.send_video_note(chat_id=update.effective_chat.id, video_note=fid)
            elif etype == "voice" and fid:
                await context.bot.send_voice(chat_id=update.effective_chat.id, voice=fid, caption=cap)
            elif etype == "audio" and fid:
                await context.bot.send_audio(chat_id=update.effective_chat.id, audio=fid, caption=cap)
            elif etype == "document" and fid:
                await context.bot.send_document(chat_id=update.effective_chat.id, document=fid, caption=cap)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text=cap)
        return

    if action == "logs" and len(parts) == 3:
        await query.answer()
        rep = db.get_report_detail(int(parts[2]))
        if not rep or not update.effective_chat:
            return
        msgs = db.get_relay_history_between(rep["reporter_id"], rep["reported_id"], limit=15)
        lines = [
            f"[{m['created_at']}] User #{m['sender_id']} ({m['media_type']}): {m['text_content'] or '[media]'}"
            for m in msgs
        ]
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"<b>Relay History ({rep['report_ref']})</b>\n" + ("\n".join(lines) if lines else "No bot relay messages between these accounts."),
            parse_mode=ParseMode.HTML,
        )
        return

    if action == "st" and len(parts) == 4:
        rep_id, new_st = int(parts[2]), parts[3]
        db.update_investigation_status(rep_id, tg_id, status=new_st)
        await query.answer(f"Status updated: {new_st}")
        return

    if action == "escalate" and len(parts) == 3:
        rep_id = int(parts[2])
        updated = db.escalate_report_case(rep_id, tg_id, note="Escalated from safety dashboard")
        await query.answer("Escalated to Super Admin", show_alert=True)
        if updated:
            for sup_tg in db.get_admin_tg_ids_with_capability("permanent_ban"):
                try:
                    await context.bot.send_message(
                        chat_id=sup_tg,
                        text=f"<b>Escalated Safety Case {updated['report_ref']}</b>\nTarget: User #{updated['reported_id']} · Review via /safety",
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass
        return

    if action == "act" and len(parts) == 4:
        rep_id, enf_action = int(parts[2]), parts[3]
        rep = db.get_report_detail(rep_id)
        if not rep:
            return
        ok, msg, _ = db.apply_safety_enforcement(
            actor_tg_id=tg_id,
            target_user_id=rep["reported_id"],
            action=enf_action,
            reason=f"Safety action from {rep['report_ref']}",
            report_id=rep_id,
        )
        await query.answer(f"{enf_action}: {msg}", show_alert=True)
        return

    if action == "ban_ask" and len(parts) == 3:
        if not can_ban:
            await query.answer("Permanent ban requires Super Admin.", show_alert=True)
            return
        await query.answer()
        rep = db.get_report_detail(int(parts[2]))
        if not rep or not update.effective_chat:
            return
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=(
                f"<b>CONFIRM PERMANENT BAN</b>\n"
                f"Target: User #{rep['reported_id']} ({rep['reported_name']})\n"
                f"Case: {rep['report_ref']}\n\n"
                f"To execute permanent removal &amp; block re-registration, send:\n"
                f"<code>/confirm_ban {rep['reported_id']} {rep['id']} &lt;written reason&gt;</code>"
            ),
            parse_mode=ParseMode.HTML,
        )
        return

    if action == "export" and len(parts) == 3:
        await query.answer()
        record = db.export_investigation_record(tg_id, int(parts[2]))
        if not record or not update.effective_chat:
            return
        raw_bytes = json.dumps(record, indent=2, default=str).encode("utf-8")
        bio = io.BytesIO(raw_bytes)
        bio.name = f"{record['report']['report_ref']}.json"
        await context.bot.send_document(
            chat_id=update.effective_chat.id,
            document=bio,
            caption=f"Exported investigation record for {record['report']['report_ref']}",
        )
        return

    if action == "purge":
        purged = db.purge_expired_evidence(actor_tg_id=tg_id)
        await query.answer(f"Purged {purged} expired closed evidence item(s).", show_alert=True)
        return

    if action == "appeals":
        await query.answer()
        appeals = db.get_pending_appeals(limit=8)
        if not appeals:
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id, text="No pending ban appeals."
                )
            return
        for ap in appeals:
            rows = []
            if can_ban:
                rows.append(
                    [
                        InlineKeyboardButton("Overturn Ban", callback_data=f"safety:appeal_ok:{ap['id']}"),
                        InlineKeyboardButton("Uphold Ban", callback_data=f"safety:appeal_no:{ap['id']}"),
                    ]
                )
            if update.effective_chat:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=(
                        f"<b>Appeal #{ap['id']}</b> · User #{ap['user_id']} ({ap['display_name']})\n"
                        f"Ban Reason: {ap['ban_reason']}\n\n{ap['appeal_text']}"
                    ),
                    reply_markup=InlineKeyboardMarkup(rows) if rows else None,
                    parse_mode=ParseMode.HTML,
                )
        return

    if action in ("appeal_ok", "appeal_no") and len(parts) == 3:
        if not can_ban:
            await query.answer("Requires Super Admin.", show_alert=True)
            return
        overturn = action == "appeal_ok"
        res_user = db.review_appeal(
            int(parts[2]), tg_id, overturn=overturn, note="Reviewed via Safety Dashboard"
        )
        await query.answer("Appeal overturned" if overturn else "Ban upheld", show_alert=True)
        if res_user:
            try:
                await context.bot.send_message(
                    chat_id=res_user["telegram_id"],
                    text=(
                        "Your Zodmate ban appeal was approved and your account access has been restored."
                        if overturn
                        else "Your Zodmate ban appeal was reviewed and the permanent ban remains upheld."
                    ),
                )
            except Exception:
                pass
