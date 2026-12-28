"""Comprehensive stdlib unit tests for Zodmate – AI Companion & Soulmate Finder."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

BOT_ROOT = Path(__file__).resolve().parent.parent
if str(BOT_ROOT) not in sys.path:
    sys.path.insert(0, str(BOT_ROOT))

from config import settings  # noqa: E402
from database import Database  # noqa: E402
from i18n import REPORT_CATEGORIES, t  # noqa: E402
from services.ai_admin import analyze_safety_flags, generate_ai_match_recommendations  # noqa: E402
from services.payments import create_checkout_session  # noqa: E402


class ZodmatePlatformTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = Database(":memory:")
        self.db.init_db()
        self.super_tg = 999001
        self.safety_tg = 999002
        self.mod_tg = 999003
        # Seed super_admin directly via env helper override in DB table
        with self.db.connect() as conn:
            now = "2026-01-01 00:00:00"
            conn.execute(
                "INSERT OR REPLACE INTO admin_roles (telegram_id, role, granted_by, created_at) VALUES (?, 'super_admin', ?, ?)",
                (self.super_tg, self.super_tg, now),
            )
            conn.execute(
                "INSERT OR REPLACE INTO admin_roles (telegram_id, role, granted_by, created_at) VALUES (?, 'safety_admin', ?, ?)",
                (self.safety_tg, self.super_tg, now),
            )
            conn.execute(
                "INSERT OR REPLACE INTO admin_roles (telegram_id, role, granted_by, created_at) VALUES (?, 'moderator', ?, ?)",
                (self.mod_tg, self.super_tg, now),
            )

    def _create_verified_member(
        self,
        tg_id: int,
        name: str,
        age: int,
        gender: str,
        interested_in: str,
        city: str = "Addis Ababa",
        purposes: list[str] | None = None,
        interests: list[str] | None = None,
        username: str | None = None,
    ) -> dict:
        self.db.upsert_user_start(tg_id, telegram_username=username or f"user_{tg_id}")
        user = self.db.update_user_fields(
            tg_id,
            accepted_privacy=1,
            display_name=name,
            age=age,
            gender=gender,
            interested_in=interested_in,
            city=city,
            bio="Warm, creative, and genuine.",
            photo_file_id=f"photo_{tg_id}",
            purposes=purposes or ["serious_relationship"],
            interests=interests or ["Coffee", "Music"],
            min_pref_age=20,
            max_pref_age=38,
            registration_complete=1,
        )
        assert user is not None
        ver_id = self.db.submit_verification(
            user_id=user["id"],
            video_file_id=f"vid_{tg_id}",
            is_video_note=True,
            duration_seconds=5,
            file_size=120000,
            auto_check_passed=True,
            auto_check_reason="Passed",
        )
        reviewed = self.db.review_verification(ver_id, True, self.super_tg, "Looks clear")
        assert reviewed is not None
        return reviewed

    def test_multilingual_localization_and_12_categories(self) -> None:
        from i18n import STRINGS, SUPPORTED_LANGUAGES

        self.assertEqual(SUPPORTED_LANGUAGES, ("en", "am", "es", "ar", "zh", "fr"))
        self.assertEqual(len(REPORT_CATEGORIES), 12)
        en_keys = set(STRINGS["en"].keys())
        for lang_code in SUPPORTED_LANGUAGES:
            self.assertEqual(set(STRINGS[lang_code].keys()), en_keys)
            for cat in REPORT_CATEGORIES:
                self.assertTrue(len(t(lang_code, f"rep_cat_{cat}")) > 3)
            menu_text = t(lang_code, "main_menu", ver_status="OK", vip_label="Free")
            if lang_code == "am":
                self.assertIn("ዞድሜት", menu_text)
            else:
                self.assertIn("Zodmate", menu_text)

    def test_dual_layer_identity_privacy_and_audit(self) -> None:
        alice = self._create_verified_member(1001, "Eden", 24, "woman", "men", username="eden_secret")
        pub = self.db.get_public_profile(alice["id"])
        assert pub is not None
        self.assertNotIn("telegram_id", pub)
        self.assertNotIn("telegram_username", pub)

        denied = self.db.get_private_identity_for_admin(1001, alice["id"])
        self.assertIsNone(denied)

        allowed = self.db.get_private_identity_for_admin(self.safety_tg, alice["id"], "Safety audit")
        assert allowed is not None
        self.assertEqual(allowed["user"]["telegram_username"], "eden_secret")
        logs = self.db.get_audit_logs(limit=5)
        self.assertTrue(any(l["action"] == "view_private_identity" for l in logs))

    def test_discovery_vip_ranking_and_mutual_match(self) -> None:
        seeker = self._create_verified_member(2001, "Dawit", 27, "man", "women")
        regular = self._create_verified_member(2002, "Hanna", 25, "woman", "men")
        vip_woman = self._create_verified_member(2003, "Selam", 26, "woman", "men")
        self.db.grant_complimentary_vip(self.super_tg, vip_woman["id"], "monthly", 30, "Promo")

        first = self.db.get_next_discovery_candidate(seeker["id"])
        assert first is not None
        self.assertEqual(first["id"], vip_woman["id"])

        matched, match_id = self.db.record_swipe(seeker["id"], regular["id"], "like")
        self.assertFalse(matched)
        matched2, match_id2 = self.db.record_swipe(regular["id"], seeker["id"], "like")
        self.assertTrue(matched2)
        self.assertIsNotNone(match_id2)

        peer = self.db.can_relay_between(seeker["id"], "match", int(match_id2))
        assert peer is not None
        self.assertEqual(peer["id"], regular["id"])

    def test_safety_report_evidence_audit_and_underage_protection(self) -> None:
        reporter = self._create_verified_member(3001, "Abel", 26, "man", "women")
        suspect = self._create_verified_member(3002, "Suspect", 22, "woman", "men")

        res = self.db.submit_safety_report(
            reporter_id=reporter["id"],
            reported_id=suspect["id"],
            category="underage",
            reason="Claims to be 16 years old in private messages.",
            evidence_items=[
                {"evidence_type": "photo", "file_id": "scr_1", "text_content": "Chat screenshot"},
                {"evidence_type": "text", "text_content": "Exact quote timestamped"},
            ],
            conversation_ref="match-1",
            block_reported=True,
        )
        self.assertTrue(res["report_ref"].startswith("ZOD-REP-"))
        self.assertEqual(res["severity"], "urgent")
        self.assertEqual(res["evidence_count"], 2)
        self.assertTrue(res["is_underage_flag"])

        # Verify urgent underage protection applied immediate discovery & contact lock
        updated_suspect = self.db.get_user_by_id(suspect["id"])
        assert updated_suspect is not None
        self.assertEqual(updated_suspect["under_safety_restriction"], 1)
        self.assertFalse(self.db.can_user_send_message_request(reporter["id"], suspect["id"]))
        self.assertIsNone(self.db.get_next_discovery_candidate(suspect["id"]))

        # Confidential evidence access logs every admin inspection
        ev = self.db.get_report_evidence_for_admin(self.safety_tg, res["id"])
        assert ev is not None
        self.assertEqual(len(ev), 2)
        access_logs = self.db.get_evidence_access_logs(res["id"])
        self.assertEqual(len(access_logs), 1)
        self.assertEqual(access_logs[0]["actor_role"], "safety_admin")

        # Unauthorized member cannot inspect evidence
        self.assertIsNone(self.db.get_report_evidence_for_admin(reporter["telegram_id"], res["id"]))

    def test_permanent_ban_rbac_banned_identifiers_and_appeal(self) -> None:
        reporter = self._create_verified_member(4001, "Meron", 24, "woman", "men")
        scammer = self._create_verified_member(4002, "ScamAcc", 29, "man", "women", username="scammer_handle")

        rep = self.db.submit_safety_report(
            reporter_id=reporter["id"],
            reported_id=scammer["id"],
            category="scam_fraud",
            reason="Requested wire transfer under false pretenses.",
            evidence_items=[{"evidence_type": "text", "text_content": "Bank request"}],
        )

        # Moderator / safety_admin cannot issue permanent ban (Super Admin only)
        ok_mod, msg_mod, _ = self.db.apply_safety_enforcement(
            self.safety_tg, scammer["id"], "permanent_ban", "Confirmed scammer", report_id=rep["id"]
        )
        self.assertFalse(ok_mod)
        self.assertIn("Super Administrator", msg_mod)

        # Super Admin must supply written reason
        ok_empty, _, _ = self.db.apply_safety_enforcement(
            self.super_tg, scammer["id"], "permanent_ban", "no", report_id=rep["id"]
        )
        self.assertFalse(ok_empty)

        ok_ban, _, banned_user = self.db.apply_safety_enforcement(
            self.super_tg,
            scammer["id"],
            "permanent_ban",
            "Verified financial fraud & extortion evidence",
            report_id=rep["id"],
        )
        self.assertTrue(ok_ban)
        assert banned_user is not None
        self.assertEqual(banned_user["is_permanently_banned"], 1)

        # Banned identifier blocks re-registration by TG ID or username
        self.assertIsNotNone(self.db.is_telegram_id_banned(4002))
        self.assertIsNotNone(self.db.is_telegram_id_banned(999999, "scammer_handle"))

        # Appeal submission does NOT auto-restore access
        ok_ap, st_ap, ap_id = self.db.submit_appeal(
            4002, "I believe this report was made in error and request review."
        )
        self.assertTrue(ok_ap)
        self.assertEqual(st_ap, "submitted")
        still_banned = self.db.get_user_by_id(scammer["id"])
        assert still_banned is not None
        self.assertEqual(still_banned["is_permanently_banned"], 1)

        # Super Admin can uphold or overturn appeal
        assert ap_id is not None
        restored = self.db.review_appeal(ap_id, self.super_tg, overturn=False, note="Evidence confirmed")
        assert restored is not None
        self.assertEqual(restored["is_permanently_banned"], 1)

    def test_report_rate_limit_duplicate_and_emergency_controls(self) -> None:
        u1 = self._create_verified_member(5001, "Liam", 25, "man", "women")
        u2 = self._create_verified_member(5002, "Sara", 24, "woman", "men")
        u3 = self._create_verified_member(5003, "Nati", 27, "man", "women")

        # Emergency controls: pause incoming messages, cancel pending requests, hide profile
        self.db.create_message_request(u1["id"], u2["id"], "text", "Hello!")
        paused = self.db.toggle_messaging_paused(5002)
        self.assertTrue(paused)
        self.assertFalse(self.db.can_user_send_message_request(u1["id"], u2["id"]))

        cancelled_count = self.db.cancel_all_pending_requests(u2["id"])
        self.assertEqual(cancelled_count, 1)

        hidden = self.db.toggle_hidden_profile(5002)
        self.assertTrue(hidden)
        self.assertIsNone(self.db.get_next_discovery_candidate(u3["id"]))

        # Duplicate report protection
        self.db.submit_safety_report(u1["id"], u3["id"], "harassment_stalking", "Repeated harassment messages.")
        ok_dup, err_dup = self.db.check_report_eligibility(u1["id"], u3["id"], "harassment_stalking")
        self.assertFalse(ok_dup)
        self.assertEqual(err_dup, "duplicate")

        # 24h rate limit (5 reports max)
        for idx, cat in enumerate(("scam_fraud", "catfishing", "fake_impersonation", "abusive_content")):
            self.db.submit_safety_report(u1["id"], u3["id"], cat, f"Incident #{idx} details logged here.")
        ok_rate, err_rate = self.db.check_report_eligibility(u1["id"], u3["id"], "other_safety")
        self.assertFalse(ok_rate)
        self.assertEqual(err_rate, "rate_limited")

    def test_evidence_retention_purge_preserves_open_cases(self) -> None:
        u1 = self._create_verified_member(6001, "Ruth", 25, "woman", "men")
        u2 = self._create_verified_member(6002, "Yonas", 28, "man", "women")

        open_rep = self.db.submit_safety_report(
            u1["id"], u2["id"], "threats_blackmail", "Sent extortion threats.",
            evidence_items=[{"evidence_type": "text", "text_content": "Open case evidence"}],
        )
        closed_rep = self.db.submit_safety_report(
            u1["id"], u2["id"], "other_safety", "Minor misunderstanding resolved.",
            evidence_items=[{"evidence_type": "text", "text_content": "Closed case evidence"}],
        )
        self.db.update_investigation_status(closed_rep["id"], self.safety_tg, status="closed")

        # Backdate expiration timestamps in DB to simulate aged evidence
        past = (datetime.now(timezone.utc) - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S")
        with self.db.connect() as conn:
            conn.execute("UPDATE report_evidence SET expires_at = ?", (past,))

        purged = self.db.purge_expired_evidence(self.safety_tg)
        self.assertEqual(purged, 1)

        open_ev = self.db.get_report_evidence_for_admin(self.safety_tg, open_rep["id"])
        closed_ev = self.db.get_report_evidence_for_admin(self.safety_tg, closed_rep["id"])
        assert open_ev is not None and closed_ev is not None
        self.assertEqual(len(open_ev), 1)
        self.assertEqual(len(closed_ev), 0)

    def test_ai_matchmaking_consent_gate_and_payments(self) -> None:
        a = self._create_verified_member(7001, "Noah", 28, "man", "women", interests=["Coffee", "Jazz"])
        b = self._create_verified_member(7002, "Lily", 26, "woman", "men", interests=["Coffee", "Jazz"])

        recs = generate_ai_match_recommendations(self.db, max_pairs=2)
        self.assertEqual(len(recs), 1)
        rec = recs[0]
        approved = self.db.admin_review_recommendation(rec["id"], True, self.super_tg)
        assert approved is not None
        step1 = self.db.respond_recommendation_consent(rec["id"], a["id"], True)
        assert step1 is not None
        self.assertIsNone(step1["resulting_match_id"])
        step2 = self.db.respond_recommendation_consent(rec["id"], b["id"], True)
        assert step2 is not None
        self.assertIsNotNone(step2["resulting_match_id"])

        sess = create_checkout_session("telebirr", a["id"], "monthly", "VIP Monthly", 499.0, 9.99)
        self.assertTrue(sess.reference.startswith("ZOD-"))
        pay_id = self.db.create_payment(a["id"], "monthly", "telebirr", 499.0, "ETB", sess.reference)
        vip_u = self.db.verify_payment_and_activate_vip(pay_id, True, self.super_tg, "Verified")
        assert vip_u is not None
        self.assertTrue(vip_u["is_vip_active"])

        # Safety flags analysis runs cleanly
        flags = analyze_safety_flags(self.db)
        self.assertIsInstance(flags, list)

    def test_targeted_announcements_all_single_selected_filtered(self) -> None:
        u1 = self._create_verified_member(8001, "Selam", 25, "woman", "men", city="Addis Ababa")
        u2 = self._create_verified_member(8002, "Carlos", 29, "man", "women", city="Madrid")
        u3 = self._create_verified_member(8003, "Nadia", 27, "woman", "men", city="Addis Ababa")
        u4 = self._create_verified_member(8004, "BannedAcc", 30, "man", "women", city="Addis Ababa")
        self.db.update_user_fields(8001, language="am")
        self.db.update_user_fields(8002, language="es")
        self.db.update_user_fields(8003, language="fr")
        self.db.grant_complimentary_vip(self.super_tg, u1["id"], "monthly", 30, "VIP")
        self.db.apply_safety_enforcement(
            self.super_tg, u4["id"], "permanent_ban", "Confirmed scammer account"
        )

        # 1. All users (excludes permanently banned u4)
        all_recips = self.db.select_announcement_recipients(mode="all")
        self.assertEqual({u["id"] for u in all_recips}, {u1["id"], u2["id"], u3["id"]})

        # 2. Single user
        single_recips = self.db.select_announcement_recipients(mode="single", user_id=u2["id"])
        self.assertEqual([u["id"] for u in single_recips], [u2["id"]])
        self.db.record_announcement_broadcast(
            self.super_tg, "single", f"User #{u2['id']}", "Welcome to Madrid events!", single_recips
        )

        # 3. Selected users
        sel_recips = self.db.select_announcement_recipients(
            mode="selected", user_ids=[u1["id"], u3["id"], u4["id"]]
        )
        self.assertEqual({u["id"] for u in sel_recips}, {u1["id"], u3["id"]})

        # 4. Filtered users (city=Addis, language=am, vip_only=True)
        flt_recips = self.db.select_announcement_recipients(
            mode="filtered",
            filters={"city": "Addis", "language": "am", "vip_only": True, "verification_status": "approved"},
        )
        self.assertEqual([u["id"] for u in flt_recips], [u1["id"]])
        self.db.record_announcement_broadcast(
            self.super_tg, "filtered", "city~Addis, lang=am, vip=1", "VIP Addis Notice", flt_recips
        )

        anns = self.db.list_announcements(limit=5)
        self.assertEqual(len(anns), 2)
        u1_thread = self.db.get_admin_conversation(u1["id"], limit=5)
        self.assertTrue(any(m["is_announcement"] == 1 and "VIP Addis Notice" in m["message_text"] for m in u1_thread))

    def test_setup_bot_env_and_public_commands_privacy(self) -> None:
        from setup_bot import PUBLIC_BOT_COMMANDS, mask_secret, parse_env_file, write_env_file

        cmd_names = {c["command"] for c in PUBLIC_BOT_COMMANDS}
        self.assertTrue({"start", "menu", "zodmate", "discover", "matches", "requests", "vip", "settings"}.issubset(cmd_names))
        # Admin & safety commands must never appear in the public BotFather command menu
        for hidden in ("admin", "safety", "announce", "announce_user", "confirm_ban", "identity"):
            self.assertNotIn(hidden, cmd_names)

        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            write_env_file(
                env_path,
                {
                    "TELEGRAM_BOT_TOKEN": "123456:ABCDEF_test_token",
                    "GEMINI_API_KEY": "AIzaSyTestKey1234",
                    "SUPER_ADMIN_TELEGRAM_IDS": "999001",
                    "ADMIN_TELEGRAM_IDS": "999001",
                },
            )
            parsed = parse_env_file(env_path)
            self.assertEqual(parsed["TELEGRAM_BOT_TOKEN"], "123456:ABCDEF_test_token")
            self.assertEqual(parsed["SUPER_ADMIN_TELEGRAM_IDS"], "999001")
            self.assertEqual(mask_secret("123456:ABCDEF_test_token"), "1234...oken")

    def test_settings_menu_no_kwarg_collision_and_media_controls(self) -> None:
        from i18n import SUPPORTED_LANGUAGES, language_label

        # Regression test: t(lang, "settings_menu", ..., lang=...) must never raise TypeError
        for code in SUPPORTED_LANGUAGES:
            rendered = t(
                code,
                "settings_menu",
                name="Eden",
                age=25,
                city="Addis Ababa",
                min_age=22,
                max_age=35,
                lang=language_label(code),
                vip_badge="Yes",
                hidden="No",
                ver_status="Approved",
            )
            self.assertIn("Eden", rendered)

        u1 = self._create_verified_member(9001, "Alpha", 25, "woman", "men")
        u2 = self._create_verified_member(9002, "Beta", 27, "man", "women")
        # Create an unverified registered member u3
        self.db.upsert_user_start(9003)
        self.db.update_user_fields(
            9003,
            accepted_privacy=1,
            display_name="Gamma",
            age=26,
            gender="man",
            interested_in="women",
            city="Addis Ababa",
            bio="Hello world here",
            purposes=["serious_relationship"],
            min_pref_age=20,
            max_pref_age=35,
            registration_complete=1,
        )
        u3 = self.db.get_user_by_tg_id(9003)
        assert u3 is not None

        # Strict discovery blocks unverified u3 by default
        self.assertIsNone(self.db.get_next_discovery_candidate(u3["id"]))
        # Turning require_verified_for_discovery OFF lets u3 enter discovery
        self.db.set_platform_setting(self.super_tg, "require_verified_for_discovery", "0")
        cand = self.db.get_next_discovery_candidate(u3["id"])
        self.assertIsNotNone(cand)
        self.assertEqual(cand["id"], u1["id"])

        # Clear media & purge reviewed verification media refs
        stats_before = self.db.get_media_storage_stats()
        self.assertGreaterEqual(stats_before["purgeable_video_refs"], 2)
        purged = self.db.purge_completed_verification_media(self.super_tg)
        self.assertGreaterEqual(purged, 2)
        self.assertTrue(self.db.clear_user_media(self.super_tg, u2["id"]))
        u2_after = self.db.get_user_by_id(u2["id"])
        assert u2_after is not None
        self.assertIsNone(u2_after["photo_file_id"])

    def test_reciprocal_want_age_hobby_and_shuffled_timeline(self) -> None:
        # Man (23) wanting women aged 18-24 for serious_relationship + Coffee hobby
        man = self._create_verified_member(9501, "Yonas", 23, "man", "women")
        self.db.update_user_fields(
            9501, min_pref_age=18, max_pref_age=24, purposes=["serious_relationship"], interests=["Coffee", "Music"]
        )
        # Eligible woman 1 (20), eligible woman 2 (22), out-of-range woman 3 (28), ineligible man 4 (21)
        w1 = self._create_verified_member(9502, "Hanna", 20, "woman", "men")
        self.db.update_user_fields(
            9502, min_pref_age=20, max_pref_age=28, purposes=["serious_relationship"], interests=["Coffee", "Books"]
        )
        w2 = self._create_verified_member(9503, "Meron", 22, "woman", "men")
        self.db.update_user_fields(
            9503, min_pref_age=18, max_pref_age=30, purposes=["serious_relationship"], interests=["Travel", "Music"]
        )
        w_too_old = self._create_verified_member(9504, "Sara", 28, "woman", "men")
        self.db.update_user_fields(
            9504, min_pref_age=20, max_pref_age=35, purposes=["serious_relationship"], interests=["Coffee"]
        )
        other_man = self._create_verified_member(9505, "Kebede", 21, "man", "women")
        self.db.update_user_fields(
            9505, min_pref_age=18, max_pref_age=24, purposes=["serious_relationship"], interests=["Coffee"]
        )

        # Repeatedly sample to verify both w1 and w2 can appear (shuffled) while w_too_old and other_man never do
        seen_ids = set()
        for _ in range(25):
            cand = self.db.get_next_discovery_candidate(man["id"])
            assert cand is not None
            self.assertIn(cand["id"], {w1["id"], w2["id"]})
            self.assertNotIn(cand["id"], {w_too_old["id"], other_man["id"]})
            seen_ids.add(cand["id"])
        self.assertEqual(seen_ids, {w1["id"], w2["id"]})

        # Verify profile_card renders name, age, wants, hobbies, and bio
        card = t(
            "en",
            "profile_card",
            name=w1["display_name"],
            age=w1["age"],
            vip_tag="",
            city=w1["city"],
            verified_label="Verified",
            activity_label="Active recently",
            purposes="Serious relationship",
            interests="Coffee, Books",
            bio="Love coffee and jazz",
        )
        self.assertIn("Hanna, 20", card)
        self.assertIn("Looking for: Serious relationship", card)
        self.assertIn("Hobbies: Coffee, Books", card)
        self.assertIn("Love coffee and jazz", card)

    def test_telegram_username_sync_and_match_contact_modes(self) -> None:
        # User 9601 starts without a Telegram username, then sets one later; 9602 has no username (uses tg://user?id fallback)
        self.db.upsert_user_start(9601, telegram_username=None)
        u1 = self.db.update_user_fields(
            9601,
            accepted_privacy=1,
            display_name="Zelex",
            age=27,
            gender="man",
            interested_in="women",
            city="Addis Abeba",
            bio="Want to meet my soulmate",
            registration_complete=1,
        )
        assert u1 is not None
        self.assertIsNone(u1["telegram_username"])

        # Refreshing activity syncs newly added @username cleanly (stripping @)
        self.db.touch_user_activity(9601, "@zelex_great")
        u1_refreshed = self.db.get_user_by_tg_id(9601)
        assert u1_refreshed is not None
        self.assertEqual(u1_refreshed["telegram_username"], "zelex_great")

        self.db.upsert_user_start(9602, telegram_username=None)
        u2 = self.db.update_user_fields(
            9602,
            accepted_privacy=1,
            display_name="Mariam",
            age=24,
            gender="woman",
            interested_in="men",
            city="Addis Abeba",
            bio="Honest and kind soul",
            registration_complete=1,
        )
        assert u2 is not None
        # Ensure u2 stays without a username for tg:// fallback verification
        self.db.touch_user_activity(9602, None)

        self.db.record_swipe(u1["id"], u2["id"], "like")
        matched, match_id = self.db.record_swipe(u2["id"], u1["id"], "like")
        self.assertTrue(matched)
        assert match_id is not None

        # Default mode ("consent"): neither peer's Telegram link is exposed before consent
        self.assertIsNone(self.db.get_visible_peer_telegram_contact(u1["id"], "match", match_id))
        self.assertIsNone(self.db.get_visible_peer_telegram_contact(u2["id"], "match", match_id))

        # u1 consents to share -> u2 receives clickable https://t.me/zelex_great link
        share_res = self.db.share_telegram_contact(u1["id"], "match", match_id)
        assert share_res is not None
        self.assertTrue(share_res["allowed"])
        self.assertEqual(share_res["sharer_url"], "https://t.me/zelex_great")
        self.assertEqual(share_res["sharer_handle"], "@zelex_great")

        vis_for_u2 = self.db.get_visible_peer_telegram_contact(u2["id"], "match", match_id)
        assert vis_for_u2 is not None
        self.assertEqual(vis_for_u2["url"], "https://t.me/zelex_great")
        # u1 still cannot see u2's link until u2 shares or mode is "direct"
        self.assertIsNone(self.db.get_visible_peer_telegram_contact(u1["id"], "match", match_id))

        # Direct mode exposes clickable tg://user?id=... fallback when peer has no @username
        self.db.set_platform_setting(self.super_tg, "match_contact_mode", "direct")
        vis_for_u1_direct = self.db.get_visible_peer_telegram_contact(u1["id"], "match", match_id)
        assert vis_for_u1_direct is not None
        self.assertEqual(vis_for_u1_direct["url"], "tg://user?id=9602")

        # Relay-only mode hides all Telegram links regardless of prior shares
        self.db.set_platform_setting(self.super_tg, "match_contact_mode", "relay_only")
        self.assertIsNone(self.db.get_visible_peer_telegram_contact(u2["id"], "match", match_id))
        blocked_share = self.db.share_telegram_contact(u2["id"], "match", match_id)
        assert blocked_share is not None
        self.assertFalse(blocked_share["allowed"])

    def test_edit_photo_gallery_auth_fields_and_gemini_fallback(self) -> None:
        from services.ai_admin import _gemini_model_candidates

        member = self._create_verified_member(9701, "Lia", 24, "woman", "men")
        self.assertEqual(member["photo_file_id"], "photo_9701")

        # Replace primary photo & store gallery + email/social auth personalization even after verification
        updated = self.db.update_user_fields(
            9701,
            auth_provider="email",
            email="lia@example.com",
            social_provider="instagram",
            social_handle="@lia_addis",
            photo_file_id="edited_photo_9701_v2",
            profile_photos=[
                {"file_id": "edited_photo_9701_v2", "is_primary": True, "crop": {"zoom": 1.2, "rotate": 0}},
                {"file_id": "photo_9701", "is_primary": False},
            ],
            languages=["en", "am"],
        )
        assert updated is not None
        self.assertEqual(updated["photo_file_id"], "edited_photo_9701_v2")
        self.assertEqual(updated["verification_status"], "approved")
        self.assertEqual(updated["auth_provider"], "email")
        self.assertEqual(updated["email"], "lia@example.com")
        self.assertEqual(updated["social_provider"], "instagram")
        self.assertEqual(len(updated["profile_photos"]), 2)
        self.assertEqual(updated["languages"], ["en", "am"])

        # Layer A public profile exposes safe gallery/languages but never email or telegram_id
        pub = self.db.get_public_profile(updated["id"])
        assert pub is not None
        self.assertEqual(pub["photo_file_id"], "edited_photo_9701_v2")
        self.assertEqual(len(pub["profile_photos"]), 2)
        self.assertNotIn("email", pub)
        self.assertNotIn("telegram_id", pub)

        # Gemini model fallback list prioritizes valid current aliases
        models = _gemini_model_candidates()
        self.assertIn("gemini-4-hydrogen", models)
        self.assertNotIn("gemini-2.5-flash", models)


if __name__ == "__main__":
    unittest.main()
