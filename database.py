"""SQLite database initialization and data access layer for Zodmate Platform."""

from __future__ import annotations

import json
import random
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from config import settings
from services.matching_engine import (
    DiversityConfig,
    ENGINE_VERSION,
    rank_candidates,
)

ADMIN_ROLES = (
    "super_admin",
    "admin",
    "safety_admin",
    "moderator",
    "verification_admin",
    "payment_admin",
)

ROLE_CAPABILITIES = {
    "super_admin": {
        "users",
        "identity",
        "verify",
        "moderate",
        "safety",
        "permanent_ban",
        "vip",
        "payments",
        "support",
        "announce",
        "matchmaking",
        "ai_matchmaking",
        "stats",
        "settings",
        "audit",
        "manage_roles",
    },
    "admin": {
        "users",
        "identity",
        "verify",
        "moderate",
        "safety",
        "vip",
        "payments",
        "support",
        "announce",
        "matchmaking",
        "ai_matchmaking",
        "stats",
        "settings",
        "audit",
    },
    "safety_admin": {
        "users",
        "identity",
        "safety",
        "moderate",
        "support",
        "stats",
    },
    "moderator": {"users", "moderate", "safety", "support", "stats"},
    "verification_admin": {"verify", "stats"},
    "payment_admin": {"vip", "payments", "stats"},
}

URGENT_REPORT_CATEGORIES = {
    "underage",
    "sexual_exploitation",
    "threats_blackmail",
    "illegal_dangerous",
}

HIGH_PRIORITY_REPORT_CATEGORIES = {
    "scam_fraud",
    "sexual_harassment",
    "catfishing",
    "suspicious_money",
    "harassment_stalking",
}


def compute_report_severity(category: str) -> str:
    if category in URGENT_REPORT_CATEGORIES:
        return "urgent"
    if category in HIGH_PRIORITY_REPORT_CATEGORIES:
        return "high"
    return "normal"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def parse_utc(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _gender_matches_interest(gender: str, interested_in: str) -> bool:
    if interested_in == "everyone":
        return True
    if interested_in == "women":
        return gender == "woman"
    if interested_in == "men":
        return gender == "man"
    return False


_UNSET = object()


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._memory_conn: Optional[sqlite3.Connection] = None
        if db_path == ":memory:":
            self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._memory_conn.row_factory = sqlite3.Row

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        if self._memory_conn is not None:
            conn = self._memory_conn
            conn.execute("PRAGMA foreign_keys = ON;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            return

        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    telegram_username TEXT,
                    language TEXT NOT NULL DEFAULT 'en',
                    accepted_privacy INTEGER NOT NULL DEFAULT 0,
                    display_name TEXT,
                    age INTEGER,
                    gender TEXT,
                    interested_in TEXT,
                    city TEXT,
                    bio TEXT,
                    photo_file_id TEXT,
                    purposes_json TEXT NOT NULL DEFAULT '[]',
                    interests_json TEXT NOT NULL DEFAULT '[]',
                    communication_pref TEXT DEFAULT '',
                    min_pref_age INTEGER NOT NULL DEFAULT 18,
                    max_pref_age INTEGER NOT NULL DEFAULT 45,
                    registration_complete INTEGER NOT NULL DEFAULT 0,
                    verification_status TEXT NOT NULL DEFAULT 'unsubmitted',
                    verification_note TEXT,
                    is_suspended INTEGER NOT NULL DEFAULT 0,
                    suspension_reason TEXT,
                    under_safety_restriction INTEGER NOT NULL DEFAULT 0,
                    restriction_reason TEXT,
                    is_permanently_banned INTEGER NOT NULL DEFAULT 0,
                    ban_reason TEXT,
                    messaging_paused INTEGER NOT NULL DEFAULT 0,
                    user_hidden_profile INTEGER NOT NULL DEFAULT 0,
                    warning_count INTEGER NOT NULL DEFAULT 0,
                    hidden_from_discovery INTEGER NOT NULL DEFAULT 0,
                    is_dormant INTEGER NOT NULL DEFAULT 0,
                    dormant_notified INTEGER NOT NULL DEFAULT 0,
                    vip_tier TEXT NOT NULL DEFAULT 'free',
                    vip_expires_at TEXT,
                    vip_badge_enabled INTEGER NOT NULL DEFAULT 1,
                    vip_suspended INTEGER NOT NULL DEFAULT 0,
                    vip_renewal_notified INTEGER NOT NULL DEFAULT 0,
                    last_active_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_users_tg_id ON users(telegram_id);
                CREATE INDEX IF NOT EXISTS idx_users_discovery
                    ON users(registration_complete, verification_status, is_suspended, is_permanently_banned, under_safety_restriction, is_dormant, hidden_from_discovery, user_hidden_profile);

                CREATE TABLE IF NOT EXISTS admin_roles (
                    telegram_id INTEGER PRIMARY KEY,
                    role TEXT NOT NULL CHECK(role IN ('super_admin', 'admin', 'safety_admin', 'moderator', 'verification_admin', 'payment_admin')),
                    granted_by INTEGER,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS platform_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS vip_plans (
                    code TEXT PRIMARY KEY,
                    name_en TEXT NOT NULL,
                    name_am TEXT NOT NULL,
                    duration_days INTEGER NOT NULL,
                    price_etb REAL NOT NULL,
                    price_usd REAL NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    plan_code TEXT NOT NULL,
                    provider TEXT NOT NULL CHECK(provider IN ('telebirr', 'chapa', 'stripe', 'manual', 'complimentary')),
                    amount REAL NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'ETB',
                    provider_ref TEXT,
                    proof_file_id TEXT,
                    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'verified', 'rejected', 'cancelled')),
                    reviewed_by_tg_id INTEGER,
                    review_note TEXT,
                    created_at TEXT NOT NULL,
                    reviewed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS admin_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    sender_role TEXT NOT NULL CHECK(sender_role IN ('user', 'admin')),
                    sender_tg_id INTEGER NOT NULL,
                    message_text TEXT NOT NULL,
                    delivery_status TEXT NOT NULL DEFAULT 'delivered',
                    is_announcement INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS announcements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_tg_id INTEGER NOT NULL,
                    target_mode TEXT NOT NULL CHECK(target_mode IN ('all', 'single', 'selected', 'filtered')),
                    filter_summary TEXT NOT NULL DEFAULT '',
                    message_text TEXT NOT NULL,
                    recipient_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS match_recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_a_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    user_b_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    source TEXT NOT NULL CHECK(source IN ('ai', 'manual')),
                    estimated_score INTEGER NOT NULL DEFAULT 0,
                    explanation TEXT NOT NULL,
                    shared_interests_json TEXT NOT NULL DEFAULT '[]',
                    purpose_compatibility TEXT,
                    incompatibilities TEXT,
                    mutual_like INTEGER NOT NULL DEFAULT 0,
                    suggested_intro TEXT,
                    admin_status TEXT NOT NULL DEFAULT 'pending' CHECK(admin_status IN ('pending', 'approved', 'rejected')),
                    reviewed_by_tg_id INTEGER,
                    user_a_consent TEXT NOT NULL DEFAULT 'pending' CHECK(user_a_consent IN ('pending', 'accepted', 'declined')),
                    user_b_consent TEXT NOT NULL DEFAULT 'pending' CHECK(user_b_consent IN ('pending', 'accepted', 'declined')),
                    resulting_match_id INTEGER,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS verifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    video_file_id TEXT NOT NULL,
                    is_video_note INTEGER NOT NULL DEFAULT 0,
                    duration_seconds INTEGER NOT NULL DEFAULT 0,
                    file_size INTEGER NOT NULL DEFAULT 0,
                    auto_check_passed INTEGER NOT NULL DEFAULT 0,
                    auto_check_reason TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    reviewed_by_admin_tg_id INTEGER,
                    review_note TEXT,
                    created_at TEXT NOT NULL,
                    reviewed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS swipes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    swiper_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    target_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    action TEXT NOT NULL CHECK(action IN ('like', 'dislike', 'pass')),
                    created_at TEXT NOT NULL,
                    UNIQUE(swiper_id, target_id)
                );

                CREATE TABLE IF NOT EXISTS compatibility_cache (
                    viewer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    candidate_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    engine_version TEXT NOT NULL,
                    score_json TEXT NOT NULL,
                    computed_at TEXT NOT NULL,
                    PRIMARY KEY (viewer_id, candidate_id)
                );

                CREATE TABLE IF NOT EXISTS matches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_a_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    user_b_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_a_id, user_b_id)
                );

                CREATE TABLE IF NOT EXISTS message_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    media_type TEXT NOT NULL CHECK(media_type IN ('text', 'voice', 'video', 'video_note')),
                    text_content TEXT,
                    file_id TEXT,
                    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'accepted', 'declined', 'cancelled')),
                    created_at TEXT NOT NULL,
                    responded_at TEXT
                );

                CREATE TABLE IF NOT EXISTS relay_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_type TEXT NOT NULL CHECK(conversation_type IN ('match', 'request')),
                    conversation_ref_id INTEGER NOT NULL,
                    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    recipient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    media_type TEXT NOT NULL CHECK(media_type IN ('text', 'voice', 'video', 'video_note')),
                    text_content TEXT,
                    file_id TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS direct_contact_shares (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conv_type TEXT NOT NULL CHECK(conv_type IN ('match', 'request')),
                    ref_id INTEGER NOT NULL,
                    sharer_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    recipient_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    UNIQUE(conv_type, ref_id, sharer_user_id)
                );

                CREATE TABLE IF NOT EXISTS blocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    blocker_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    blocked_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    UNIQUE(blocker_id, blocked_id)
                );

                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_ref TEXT UNIQUE NOT NULL,
                    reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    reported_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    category TEXT NOT NULL DEFAULT 'other_safety',
                    severity TEXT NOT NULL DEFAULT 'normal' CHECK(severity IN ('urgent', 'high', 'normal')),
                    reason TEXT NOT NULL,
                    conversation_ref TEXT,
                    is_underage_flag INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'pending'
                        CHECK(status IN ('pending', 'under_investigation', 'substantiated', 'unsubstantiated', 'closed')),
                    assigned_to_tg_id INTEGER,
                    escalated_to_super_admin INTEGER NOT NULL DEFAULT 0,
                    investigation_notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    reviewed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS report_evidence (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_id INTEGER NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
                    evidence_type TEXT NOT NULL
                        CHECK(evidence_type IN ('photo', 'video', 'video_note', 'voice', 'audio', 'document', 'forwarded_text', 'text')),
                    file_id TEXT,
                    text_content TEXT,
                    forwarded_meta TEXT,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    is_deleted INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS evidence_access_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor_tg_id INTEGER NOT NULL,
                    actor_role TEXT,
                    report_id INTEGER NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
                    evidence_id INTEGER,
                    action TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS bans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    admin_tg_id INTEGER NOT NULL,
                    report_id INTEGER REFERENCES reports(id) ON DELETE SET NULL,
                    reason TEXT NOT NULL,
                    evidence_refs TEXT,
                    is_permanent INTEGER NOT NULL DEFAULT 1,
                    suppress_notification INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS banned_identifiers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    telegram_username TEXT,
                    ban_id INTEGER NOT NULL REFERENCES bans(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS appeals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    ban_id INTEGER REFERENCES bans(id) ON DELETE SET NULL,
                    appeal_text TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'upheld', 'overturned')),
                    reviewed_by_tg_id INTEGER,
                    admin_note TEXT,
                    created_at TEXT NOT NULL,
                    reviewed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS reporter_abuse_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ai_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK(role IN ('user', 'model')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor_tg_id INTEGER,
                    actor_role TEXT,
                    action TEXT NOT NULL,
                    target_user_id INTEGER,
                    previous_status TEXT,
                    new_status TEXT,
                    reason TEXT,
                    details TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            self._ensure_user_columns(conn)
            self._ensure_default_seeds(conn)

    @staticmethod
    def _ensure_user_columns(conn: sqlite3.Connection) -> None:
        existing = {
            str(row["name"])
            for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        migrations = [
            ("auth_provider", "TEXT NOT NULL DEFAULT 'telegram'"),
            ("email", "TEXT"),
            ("social_provider", "TEXT"),
            ("social_handle", "TEXT"),
            ("profile_photos_json", "TEXT NOT NULL DEFAULT '[]'"),
            ("languages_json", "TEXT NOT NULL DEFAULT '[]'"),
        ]
        for col_name, col_def in migrations:
            if col_name not in existing:
                conn.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")

    def _ensure_default_seeds(self, conn: sqlite3.Connection) -> None:
        now = utc_now_iso()
        default_plans = [
            ("monthly", "VIP Monthly", "VIP ወርሃዊ", 30, 499.0, 9.99),
            ("quarterly", "VIP Quarterly", "VIP የ3 ወር", 90, 1299.0, 24.99),
            ("yearly", "VIP Yearly", "VIP ዓመታዊ", 365, 3999.0, 79.99),
        ]
        for code, en_name, am_name, days, etb, usd in default_plans:
            conn.execute(
                """
                INSERT OR IGNORE INTO vip_plans (
                    code, name_en, name_am, duration_days, price_etb, price_usd, is_active, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (code, en_name, am_name, days, etb, usd, now),
            )

        default_settings = {
            "require_verified_for_discovery": "1",
            "onboarding_photo_mode": "required",
            "onboarding_verification_mode": "video",
            "match_contact_mode": "consent",
            "allow_vip_priority_boost": "1",
            "intelligent_matching_enabled": "1",
            "discovery_core_ratio": "0.70",
            "discovery_complementary_ratio": "0.20",
            "discovery_exploration_ratio": "0.10",
            "inactive_hide_days": str(settings.inactive_hide_days),
            "dormant_days": str(settings.dormant_days),
            "evidence_retention_days": str(settings.evidence_retention_days),
        }
        for k, v in default_settings.items():
            conn.execute(
                "INSERT OR IGNORE INTO platform_settings (key, value, updated_at) VALUES (?, ?, ?)",
                (k, v, now),
            )

        for sup_id in settings.super_admin_telegram_ids:
            conn.execute(
                """
                INSERT OR IGNORE INTO admin_roles (telegram_id, role, granted_by, created_at)
                VALUES (?, 'super_admin', ?, ?)
                """,
                (sup_id, sup_id, now),
            )
        for adm_id in settings.admin_telegram_ids:
            conn.execute(
                """
                INSERT OR IGNORE INTO admin_roles (telegram_id, role, granted_by, created_at)
                VALUES (?, 'admin', ?, ?)
                """,
                (adm_id, adm_id, now),
            )

    @staticmethod
    def _row_to_user(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        data = dict(row)
        for json_col, target_key in (
            ("purposes_json", "purposes"),
            ("interests_json", "interests"),
            ("profile_photos_json", "profile_photos"),
            ("languages_json", "languages"),
        ):
            try:
                data[target_key] = json.loads(data.get(json_col) or "[]")
            except json.JSONDecodeError:
                data[target_key] = []
        data["is_vip_active"] = Database.compute_is_vip_active(data)
        return data

    @staticmethod
    def compute_is_vip_active(user: Dict[str, Any]) -> bool:
        if (
            user.get("vip_suspended")
            or user.get("is_permanently_banned")
            or user.get("vip_tier", "free") == "free"
        ):
            return False
        exp = parse_utc(user.get("vip_expires_at"))
        if exp is None:
            return False
        return exp > datetime.now(timezone.utc)

    # ---------------- RBAC & Audit Logs ----------------

    def get_admin_role(self, telegram_id: int) -> Optional[str]:
        if settings.is_env_super_admin(telegram_id):
            return "super_admin"
        with self.connect() as conn:
            row = conn.execute(
                "SELECT role FROM admin_roles WHERE telegram_id = ?", (telegram_id,)
            ).fetchone()
        if row:
            return str(row["role"])
        if settings.is_env_admin(telegram_id):
            return "admin"
        return None

    def has_admin_capability(self, telegram_id: int, capability: str) -> bool:
        role = self.get_admin_role(telegram_id)
        if not role:
            return False
        return capability in ROLE_CAPABILITIES.get(role, set())

    def set_admin_role(
        self, actor_tg_id: int, target_tg_id: int, role: Optional[str]
    ) -> bool:
        if not self.has_admin_capability(actor_tg_id, "manage_roles"):
            return False
        now = utc_now_iso()
        with self.connect() as conn:
            prev_row = conn.execute(
                "SELECT role FROM admin_roles WHERE telegram_id = ?", (target_tg_id,)
            ).fetchone()
            prev = prev_row["role"] if prev_row else "none"
            if role is None:
                conn.execute(
                    "DELETE FROM admin_roles WHERE telegram_id = ?", (target_tg_id,)
                )
                new_val = "none"
            else:
                if role not in ADMIN_ROLES:
                    return False
                conn.execute(
                    """
                    INSERT INTO admin_roles (telegram_id, role, granted_by, created_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(telegram_id) DO UPDATE SET role = excluded.role, granted_by = excluded.granted_by
                    """,
                    (target_tg_id, role, actor_tg_id, now),
                )
                new_val = role
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role="super_admin",
                action="admin_role_updated",
                target_user_id=None,
                previous_status=prev,
                new_status=new_val,
                reason=f"Target TG ID {target_tg_id}",
            )
        return True

    def list_admin_roles(self) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM admin_roles ORDER BY created_at ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_admin_tg_ids_with_capability(self, capability: str) -> List[int]:
        ids = set()
        for sup_id in settings.super_admin_telegram_ids:
            if capability in ROLE_CAPABILITIES["super_admin"]:
                ids.add(sup_id)
        for adm_id in settings.admin_telegram_ids:
            if capability in ROLE_CAPABILITIES["admin"]:
                ids.add(adm_id)
        with self.connect() as conn:
            rows = conn.execute("SELECT telegram_id, role FROM admin_roles").fetchall()
            for r in rows:
                if capability in ROLE_CAPABILITIES.get(r["role"], set()):
                    ids.add(int(r["telegram_id"]))
        return sorted(ids)

    def _write_audit_conn(
        self,
        conn: sqlite3.Connection,
        actor_tg_id: Optional[int],
        action: str,
        target_user_id: Optional[int] = None,
        previous_status: Optional[str] = None,
        new_status: Optional[str] = None,
        reason: Optional[str] = None,
        details: Optional[str] = None,
        actor_role: Optional[str] = None,
    ) -> None:
        conn.execute(
            """
            INSERT INTO audit_logs (
                actor_tg_id, actor_role, action, target_user_id,
                previous_status, new_status, reason, details, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                actor_tg_id,
                actor_role,
                action,
                target_user_id,
                previous_status,
                new_status,
                reason,
                details,
                utc_now_iso(),
            ),
        )

    def log_audit(
        self,
        actor_tg_id: Optional[int],
        action: str,
        target_user_id: Optional[int] = None,
        previous_status: Optional[str] = None,
        new_status: Optional[str] = None,
        reason: Optional[str] = None,
        details: Optional[str] = None,
    ) -> None:
        role = self.get_admin_role(actor_tg_id) if actor_tg_id else None
        with self.connect() as conn:
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action=action,
                target_user_id=target_user_id,
                previous_status=previous_status,
                new_status=new_status,
                reason=reason,
                details=details,
            )

    def get_audit_logs(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ---------------- Users & Dual-Layer Identity ----------------

    def is_telegram_id_banned(
        self, telegram_id: int, telegram_username: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT bi.*, b.reason, b.created_at AS banned_at
                FROM banned_identifiers bi
                JOIN bans b ON b.id = bi.ban_id
                WHERE bi.telegram_id = ?
                """,
                (telegram_id,),
            ).fetchone()
            if row:
                return dict(row)
            if telegram_username:
                row_u = conn.execute(
                    """
                    SELECT bi.*, b.reason, b.created_at AS banned_at
                    FROM banned_identifiers bi
                    JOIN bans b ON b.id = bi.ban_id
                    WHERE LOWER(bi.telegram_username) = LOWER(?)
                    """,
                    (telegram_username,),
                ).fetchone()
                if row_u:
                    return dict(row_u)
        return None

    def upsert_user_start(
        self,
        telegram_id: int,
        language: str = "en",
        telegram_username: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        clean_username = (
            telegram_username.lstrip("@").strip() or None
            if isinstance(telegram_username, str)
            else None
        )
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE users
                    SET last_active_at = ?, updated_at = ?, is_dormant = 0, hidden_from_discovery = 0,
                        telegram_username = COALESCE(?, telegram_username)
                    WHERE telegram_id = ?
                    """,
                    (now, now, clean_username, telegram_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO users (
                        telegram_id, telegram_username, language, last_active_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (telegram_id, clean_username, language, now, now, now),
                )
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
            ).fetchone()
        return self._row_to_user(row)  # type: ignore[return-value]

    def get_user_by_tg_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
            ).fetchone()
        return self._row_to_user(row)

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._row_to_user(row)

    def get_public_profile(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Layer A: Strictly sanitized public dating profile (never exposes TG ID or username)."""
        u = self.get_user_by_id(user_id)
        if not u:
            return None
        return {
            "id": u["id"],
            "display_name": u["display_name"],
            "photo_file_id": u["photo_file_id"],
            "profile_photos": u.get("profile_photos", []),
            "age": u["age"],
            "city": u["city"],
            "bio": u["bio"],
            "purposes": u["purposes"],
            "interests": u["interests"],
            "languages": u.get("languages", []),
            "verification_status": u["verification_status"],
            "min_pref_age": u["min_pref_age"],
            "max_pref_age": u["max_pref_age"],
            "interested_in": u["interested_in"],
            "last_active_at": u["last_active_at"],
            "is_vip_active": u["is_vip_active"],
            "vip_badge_visible": bool(u["is_vip_active"] and u["vip_badge_enabled"]),
        }

    def get_private_identity_for_admin(
        self, actor_tg_id: int, target_user_id: int, reason: str = "Admin review"
    ) -> Optional[Dict[str, Any]]:
        """Layer B: Private account identity, restricted to authorized admins and always audited."""
        if not self.has_admin_capability(actor_tg_id, "identity"):
            return None
        user = self.get_user_by_id(target_user_id)
        if not user:
            return None
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            ver_rows = conn.execute(
                "SELECT * FROM verifications WHERE user_id = ? ORDER BY id DESC LIMIT 5",
                (target_user_id,),
            ).fetchall()
            pay_rows = conn.execute(
                "SELECT * FROM payments WHERE user_id = ? ORDER BY id DESC LIMIT 10",
                (target_user_id,),
            ).fetchall()
            rep_rows = conn.execute(
                "SELECT * FROM reports WHERE reported_id = ? ORDER BY id DESC LIMIT 10",
                (target_user_id,),
            ).fetchall()
            msg_rows = conn.execute(
                "SELECT * FROM admin_messages WHERE user_id = ? ORDER BY id DESC LIMIT 15",
                (target_user_id,),
            ).fetchall()
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="view_private_identity",
                target_user_id=target_user_id,
                reason=reason,
            )
        return {
            "user": user,
            "verifications": [dict(r) for r in ver_rows],
            "payments": [dict(r) for r in pay_rows],
            "reports_against": [dict(r) for r in rep_rows],
            "admin_messages": [dict(r) for r in msg_rows],
        }

    def update_user_fields(self, telegram_id: int, **fields: Any) -> Optional[Dict[str, Any]]:
        if not fields:
            return self.get_user_by_tg_id(telegram_id)
        allowed = {
            "telegram_username",
            "language",
            "accepted_privacy",
            "display_name",
            "age",
            "gender",
            "interested_in",
            "city",
            "bio",
            "photo_file_id",
            "purposes_json",
            "interests_json",
            "communication_pref",
            "min_pref_age",
            "max_pref_age",
            "registration_complete",
            "verification_status",
            "verification_note",
            "is_suspended",
            "suspension_reason",
            "under_safety_restriction",
            "restriction_reason",
            "is_permanently_banned",
            "ban_reason",
            "messaging_paused",
            "user_hidden_profile",
            "warning_count",
            "hidden_from_discovery",
            "is_dormant",
            "dormant_notified",
            "vip_tier",
            "vip_expires_at",
            "vip_badge_enabled",
            "vip_suspended",
            "vip_renewal_notified",
            "last_active_at",
            "auth_provider",
            "email",
            "social_provider",
            "social_handle",
            "profile_photos_json",
            "languages_json",
        }
        payload = {k: v for k, v in fields.items() if k in allowed}
        if "purposes" in fields:
            payload["purposes_json"] = json.dumps(fields["purposes"])
        if "interests" in fields:
            payload["interests_json"] = json.dumps(fields["interests"])
        if "profile_photos" in fields:
            payload["profile_photos_json"] = json.dumps(fields["profile_photos"])
        if "languages" in fields:
            payload["languages_json"] = json.dumps(fields["languages"])
        if not payload:
            return self.get_user_by_tg_id(telegram_id)
        payload["updated_at"] = utc_now_iso()
        assignments = ", ".join(f"{col} = ?" for col in payload)
        values = list(payload.values()) + [telegram_id]
        score_relevant = {
            "age",
            "city",
            "purposes_json",
            "interests_json",
            "communication_pref",
            "min_pref_age",
            "max_pref_age",
            "vip_tier",
            "vip_expires_at",
            "vip_suspended",
        }
        with self.connect() as conn:
            conn.execute(f"UPDATE users SET {assignments} WHERE telegram_id = ?", values)
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
            ).fetchone()
            if row and score_relevant.intersection(payload.keys()):
                uid = row["id"]
                conn.execute(
                    "DELETE FROM compatibility_cache WHERE viewer_id = ? OR candidate_id = ?",
                    (uid, uid),
                )
        return self._row_to_user(row)

    def touch_user_activity(
        self, telegram_id: int, telegram_username: Any = _UNSET
    ) -> None:
        now = utc_now_iso()
        with self.connect() as conn:
            if telegram_username is not _UNSET:
                clean_username = (
                    telegram_username.lstrip("@").strip() or None
                    if isinstance(telegram_username, str)
                    else None
                )
                conn.execute(
                    """
                    UPDATE users
                    SET last_active_at = ?, is_dormant = 0, hidden_from_discovery = 0,
                        dormant_notified = 0, telegram_username = ?
                    WHERE telegram_id = ?
                    """,
                    (now, clean_username, telegram_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE users
                    SET last_active_at = ?, is_dormant = 0, hidden_from_discovery = 0, dormant_notified = 0
                    WHERE telegram_id = ?
                    """,
                    (now, telegram_id),
                )

    def run_inactivity_maintenance(
        self, hide_days: int = 30, dormant_days: int = 90
    ) -> Dict[str, List[int]]:
        now_dt = datetime.now(timezone.utc)
        hide_cutoff = (now_dt - timedelta(days=hide_days)).strftime("%Y-%m-%d %H:%M:%S")
        dormant_cutoff = (now_dt - timedelta(days=dormant_days)).strftime("%Y-%m-%d %H:%M:%S")
        newly_dormant_tg_ids: List[int] = []
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE users
                SET hidden_from_discovery = 1, updated_at = ?
                WHERE last_active_at < ? AND hidden_from_discovery = 0
                """,
                (utc_now_iso(), hide_cutoff),
            )
            dormant_rows = conn.execute(
                "SELECT id, telegram_id FROM users WHERE last_active_at < ? AND is_dormant = 0",
                (dormant_cutoff,),
            ).fetchall()
            for r in dormant_rows:
                newly_dormant_tg_ids.append(r["telegram_id"])
            conn.execute(
                """
                UPDATE users
                SET is_dormant = 1, hidden_from_discovery = 1, updated_at = ?
                WHERE last_active_at < ? AND is_dormant = 0
                """,
                (utc_now_iso(), dormant_cutoff),
            )
        return {"newly_dormant_tg_ids": newly_dormant_tg_ids}

    def delete_user_account(self, telegram_id: int) -> bool:
        with self.connect() as conn:
            user = conn.execute(
                "SELECT id, is_permanently_banned FROM users WHERE telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            if not user:
                return False
            if user["is_permanently_banned"]:
                # Preserve banned_identifiers / audit trail; do not let self-deletion evade ban
                return False
            conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))
            self._write_audit_conn(
                conn,
                actor_tg_id=telegram_id,
                action="account_deleted",
                previous_status="active",
                new_status="deleted",
                reason="User initiated self-deletion",
            )
        return True

    def list_users_for_admin(
        self, search: str = "", status_filter: str = "all", limit: int = 25
    ) -> List[Dict[str, Any]]:
        clauses = ["1=1"]
        params: List[Any] = []
        if search.strip():
            q = f"%{search.strip()}%"
            clauses.append("(display_name LIKE ? OR city LIKE ? OR CAST(id AS TEXT) = ? OR CAST(telegram_id AS TEXT) = ?)")
            params.extend([q, q, search.strip(), search.strip()])
        if status_filter == "verified":
            clauses.append("verification_status = 'approved'")
        elif status_filter == "pending":
            clauses.append("verification_status = 'pending'")
        elif status_filter == "vip":
            clauses.append("vip_tier != 'free' AND vip_suspended = 0")
        elif status_filter == "suspended":
            clauses.append("(is_suspended = 1 OR under_safety_restriction = 1)")
        elif status_filter == "banned":
            clauses.append("is_permanently_banned = 1")
        elif status_filter == "inactive":
            clauses.append("(hidden_from_discovery = 1 OR is_dormant = 1)")

        where_sql = " AND ".join(clauses)
        with self.connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM users WHERE {where_sql} ORDER BY id DESC LIMIT ?",
                (*params, limit),
            ).fetchall()
        return [self._row_to_user(r) for r in rows if r is not None]  # type: ignore[misc]

    # ---------------- Platform Settings ----------------

    def get_platform_settings(self) -> Dict[str, str]:
        with self.connect() as conn:
            rows = conn.execute("SELECT key, value FROM platform_settings").fetchall()
        return {r["key"]: r["value"] for r in rows}

    def set_platform_setting(
        self, actor_tg_id: int, key: str, value: str
    ) -> None:
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            old = conn.execute(
                "SELECT value FROM platform_settings WHERE key = ?", (key,)
            ).fetchone()
            conn.execute(
                """
                INSERT INTO platform_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, value, utc_now_iso()),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="setting_updated",
                previous_status=old["value"] if old else None,
                new_status=value,
                reason=f"Updated {key}",
            )

    # ---------------- VIP Plans, Payments & Subscriptions ----------------

    def list_vip_plans(self, active_only: bool = True) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            q = "SELECT * FROM vip_plans"
            if active_only:
                q += " WHERE is_active = 1"
            q += " ORDER BY duration_days ASC"
            rows = conn.execute(q).fetchall()
        return [dict(r) for r in rows]

    def get_vip_plan(self, code: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM vip_plans WHERE code = ?", (code,)
            ).fetchone()
        return dict(row) if row else None

    def update_vip_plan(
        self,
        actor_tg_id: int,
        code: str,
        duration_days: int,
        price_etb: float,
        price_usd: float,
    ) -> Optional[Dict[str, Any]]:
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            old = conn.execute(
                "SELECT * FROM vip_plans WHERE code = ?", (code,)
            ).fetchone()
            if not old:
                return None
            conn.execute(
                """
                UPDATE vip_plans
                SET duration_days = ?, price_etb = ?, price_usd = ?, updated_at = ?
                WHERE code = ?
                """,
                (duration_days, price_etb, price_usd, utc_now_iso(), code),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="vip_plan_updated",
                previous_status=f"{old['price_etb']} ETB / {old['duration_days']}d",
                new_status=f"{price_etb} ETB / {duration_days}d",
                reason=f"Plan {code}",
            )
        return self.get_vip_plan(code)

    def create_payment(
        self,
        user_id: int,
        plan_code: str,
        provider: str,
        amount: float,
        currency: str,
        provider_ref: str = "",
        proof_file_id: Optional[str] = None,
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO payments (
                    user_id, plan_code, provider, amount, currency, provider_ref, proof_file_id, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    user_id,
                    plan_code,
                    provider,
                    amount,
                    currency,
                    provider_ref,
                    proof_file_id,
                    utc_now_iso(),
                ),
            )
            return int(cur.lastrowid)

    def list_payments(
        self, status: Optional[str] = None, user_id: Optional[int] = None, limit: int = 20
    ) -> List[Dict[str, Any]]:
        clauses = ["1=1"]
        params: List[Any] = []
        if status:
            clauses.append("p.status = ?")
            params.append(status)
        if user_id is not None:
            clauses.append("p.user_id = ?")
            params.append(user_id)
        with self.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT p.*, u.display_name, u.telegram_id
                FROM payments p
                JOIN users u ON u.id = p.user_id
                WHERE {' AND '.join(clauses)}
                ORDER BY p.id DESC LIMIT ?
                """,
                (*params, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def verify_payment_and_activate_vip(
        self,
        payment_id: int,
        approved: bool,
        admin_tg_id: int,
        note: str = "",
    ) -> Optional[Dict[str, Any]]:
        now_dt = datetime.now(timezone.utc)
        now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        role = self.get_admin_role(admin_tg_id)
        with self.connect() as conn:
            pay = conn.execute(
                "SELECT * FROM payments WHERE id = ?", (payment_id,)
            ).fetchone()
            if not pay:
                return None
            new_pay_status = "verified" if approved else "rejected"
            conn.execute(
                """
                UPDATE payments
                SET status = ?, reviewed_by_tg_id = ?, review_note = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (new_pay_status, admin_tg_id, note, now_str, payment_id),
            )
            user_id = pay["user_id"]
            if approved:
                plan = conn.execute(
                    "SELECT * FROM vip_plans WHERE code = ?", (pay["plan_code"],)
                ).fetchone()
                days = int(plan["duration_days"]) if plan else 30
                u_row = conn.execute(
                    "SELECT vip_tier, vip_expires_at FROM users WHERE id = ?", (user_id,)
                ).fetchone()
                base_dt = now_dt
                if u_row and u_row["vip_expires_at"]:
                    existing_exp = parse_utc(u_row["vip_expires_at"])
                    if existing_exp and existing_exp > now_dt:
                        base_dt = existing_exp
                expires_str = (base_dt + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
                conn.execute(
                    """
                    UPDATE users
                    SET vip_tier = ?, vip_expires_at = ?, vip_suspended = 0,
                        vip_renewal_notified = 0, updated_at = ?
                    WHERE id = ?
                    """,
                    (pay["plan_code"], expires_str, now_str, user_id),
                )
            self._write_audit_conn(
                conn,
                actor_tg_id=admin_tg_id,
                actor_role=role,
                action=f"payment_{new_pay_status}",
                target_user_id=user_id,
                previous_status=pay["status"],
                new_status=new_pay_status,
                reason=note or f"Payment #{payment_id}",
            )
        return self.get_user_by_id(user_id)

    def grant_complimentary_vip(
        self, actor_tg_id: int, user_id: int, plan_code: str = "monthly", days: int = 30, reason: str = ""
    ) -> Optional[Dict[str, Any]]:
        now_dt = datetime.now(timezone.utc)
        now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        exp_str = (now_dt + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            u = conn.execute("SELECT vip_tier FROM users WHERE id = ?", (user_id,)).fetchone()
            if not u:
                return None
            conn.execute(
                """
                INSERT INTO payments (
                    user_id, plan_code, provider, amount, currency, provider_ref, status,
                    reviewed_by_tg_id, review_note, created_at, reviewed_at
                ) VALUES (?, ?, 'complimentary', 0.0, 'ETB', 'COMP', 'verified', ?, ?, ?, ?)
                """,
                (user_id, plan_code, actor_tg_id, reason or "Complimentary VIP", now_str, now_str),
            )
            conn.execute(
                """
                UPDATE users
                SET vip_tier = ?, vip_expires_at = ?, vip_suspended = 0, vip_renewal_notified = 0, updated_at = ?
                WHERE id = ?
                """,
                (plan_code, exp_str, now_str, user_id),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="vip_complimentary_granted",
                target_user_id=user_id,
                previous_status=u["vip_tier"],
                new_status=f"{plan_code} ({days}d)",
                reason=reason or "Complimentary VIP grant",
            )
        return self.get_user_by_id(user_id)

    def set_vip_suspension(
        self, actor_tg_id: int, user_id: int, suspended: bool, reason: str = ""
    ) -> Optional[Dict[str, Any]]:
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            u = conn.execute(
                "SELECT vip_suspended, vip_tier FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if not u:
                return None
            conn.execute(
                "UPDATE users SET vip_suspended = ?, updated_at = ? WHERE id = ?",
                (1 if suspended else 0, utc_now_iso(), user_id),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="vip_suspended" if suspended else "vip_restored",
                target_user_id=user_id,
                previous_status="suspended" if u["vip_suspended"] else "active",
                new_status="suspended" if suspended else "active",
                reason=reason,
            )
        return self.get_user_by_id(user_id)

    def cancel_user_vip(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        return self.update_user_fields(
            telegram_id, vip_tier="free", vip_expires_at=None, vip_suspended=0
        )

    def get_expiring_vip_users(self, within_days: int = 3) -> List[Dict[str, Any]]:
        now_dt = datetime.now(timezone.utc)
        cutoff = (now_dt + timedelta(days=within_days)).strftime("%Y-%m-%d %H:%M:%S")
        now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM users
                WHERE vip_tier != 'free'
                  AND vip_suspended = 0
                  AND is_permanently_banned = 0
                  AND vip_renewal_notified = 0
                  AND vip_expires_at IS NOT NULL
                  AND vip_expires_at > ?
                  AND vip_expires_at <= ?
                """,
                (now_str, cutoff),
            ).fetchall()
        return [self._row_to_user(r) for r in rows if r is not None]  # type: ignore[misc]

    # ---------------- Contact Admin & Announcements ----------------

    def create_admin_message(
        self,
        user_id: int,
        sender_role: str,
        sender_tg_id: int,
        message_text: str,
        is_announcement: bool = False,
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO admin_messages (
                    user_id, sender_role, sender_tg_id, message_text,
                    delivery_status, is_announcement, created_at
                ) VALUES (?, ?, ?, ?, 'delivered', ?, ?)
                """,
                (
                    user_id,
                    sender_role,
                    sender_tg_id,
                    message_text,
                    1 if is_announcement else 0,
                    utc_now_iso(),
                ),
            )
            return int(cur.lastrowid)

    def get_admin_conversation(self, user_id: int, limit: int = 15) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM admin_messages
                WHERE user_id = ?
                ORDER BY id DESC LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def get_recent_user_support_threads(self, limit: int = 15) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT am.user_id, u.display_name, u.age, u.city,
                       MAX(am.id) AS last_msg_id,
                       MAX(am.created_at) AS last_at
                FROM admin_messages am
                JOIN users u ON u.id = am.user_id
                WHERE am.is_announcement = 0
                GROUP BY am.user_id
                ORDER BY last_msg_id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def select_announcement_recipients(
        self,
        mode: str = "all",
        user_id: Optional[int] = None,
        user_ids: Optional[List[int]] = None,
        filters: Optional[Dict[str, Any]] = None,
        include_suspended: bool = False,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """Select announcement recipients for all, single, selected, or filtered modes."""
        clauses = ["is_permanently_banned = 0"]
        params: List[Any] = []
        if not include_suspended:
            clauses.append("is_suspended = 0")

        if mode == "single":
            if user_id is None:
                return []
            clauses.append("id = ?")
            params.append(int(user_id))
        elif mode == "selected":
            clean_ids = sorted({int(uid) for uid in (user_ids or []) if int(uid) > 0})
            if not clean_ids:
                return []
            placeholders = ",".join("?" for _ in clean_ids)
            clauses.append(f"id IN ({placeholders})")
            params.extend(clean_ids)
        elif mode == "filtered" and filters:
            lang = str(filters.get("language") or "").strip().lower()
            if lang and lang != "all":
                clauses.append("language = ?")
                params.append(lang)
            ver = str(filters.get("verification_status") or "").strip().lower()
            if ver and ver != "all":
                clauses.append("verification_status = ?")
                params.append(ver)
            if filters.get("vip_only"):
                clauses.append("vip_tier != 'free' AND vip_suspended = 0")
            elif filters.get("free_only"):
                clauses.append("(vip_tier = 'free' OR vip_suspended = 1)")
            city = str(filters.get("city") or "").strip()
            if city:
                clauses.append("LOWER(COALESCE(city, '')) LIKE ?")
                params.append(f"%{city.lower()}%")
            gender = str(filters.get("gender") or "").strip().lower()
            if gender and gender != "all":
                clauses.append("gender = ?")
                params.append(gender)
            if filters.get("min_age") is not None:
                clauses.append("COALESCE(age, 18) >= ?")
                params.append(int(filters["min_age"]))
            if filters.get("max_age") is not None:
                clauses.append("COALESCE(age, 99) <= ?")
                params.append(int(filters["max_age"]))
            purpose = str(filters.get("purpose") or "").strip()
            if purpose:
                clauses.append("purposes_json LIKE ?")
                params.append(f'%"{purpose}"%')
            if filters.get("active_within_days") is not None:
                cutoff = (
                    datetime.now(timezone.utc)
                    - timedelta(days=max(1, int(filters["active_within_days"])))
                ).strftime("%Y-%m-%d %H:%M:%S")
                clauses.append("last_active_at >= ?")
                params.append(cutoff)

        where_sql = " AND ".join(clauses)
        with self.connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM users WHERE {where_sql} ORDER BY id ASC LIMIT ?",
                (*params, limit),
            ).fetchall()
        return [self._row_to_user(r) for r in rows if r is not None]  # type: ignore[misc]

    def record_announcement_broadcast(
        self,
        actor_tg_id: int,
        target_mode: str,
        filter_summary: str,
        message_text: str,
        recipients: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        mode = target_mode if target_mode in ("all", "single", "selected", "filtered") else "all"
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO announcements (
                    sender_tg_id, target_mode, filter_summary, message_text, recipient_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (actor_tg_id, mode, filter_summary, message_text, len(recipients), now),
            )
            ann_id = int(cur.lastrowid)
            for u in recipients:
                conn.execute(
                    """
                    INSERT INTO admin_messages (
                        user_id, sender_role, sender_tg_id, message_text,
                        delivery_status, is_announcement, created_at
                    ) VALUES (?, 'admin', ?, ?, 'delivered', 1, ?)
                    """,
                    (u["id"], actor_tg_id, message_text, now),
                )
        self.log_audit(
            actor_tg_id=actor_tg_id,
            action="broadcast_announcement",
            target_user_id=recipients[0]["id"] if mode == "single" and recipients else None,
            new_status=f"{mode}:{len(recipients)}",
            reason=f"[{filter_summary or mode}] {message_text[:100]}",
        )
        return {
            "id": ann_id,
            "target_mode": mode,
            "filter_summary": filter_summary,
            "recipient_count": len(recipients),
            "created_at": now,
        }

    def list_announcements(self, limit: int = 15) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM announcements ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ---------------- Verification ----------------

    def submit_verification(
        self,
        user_id: int,
        video_file_id: str,
        is_video_note: bool,
        duration_seconds: int,
        file_size: int,
        auto_check_passed: bool,
        auto_check_reason: str,
    ) -> int:
        now = utc_now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO verifications (
                    user_id, video_file_id, is_video_note, duration_seconds, file_size,
                    auto_check_passed, auto_check_reason, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    user_id,
                    video_file_id,
                    1 if is_video_note else 0,
                    duration_seconds,
                    file_size,
                    1 if auto_check_passed else 0,
                    auto_check_reason,
                    now,
                ),
            )
            conn.execute(
                """
                UPDATE users
                SET verification_status = 'pending', verification_note = ?, updated_at = ?
                WHERE id = ?
                """,
                (auto_check_reason, now, user_id),
            )
            return int(cur.lastrowid)

    def get_pending_verifications(self, limit: int = 10) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT v.*, u.telegram_id, u.display_name, u.age, u.city, u.language, u.photo_file_id
                FROM verifications v
                JOIN users u ON u.id = v.user_id
                WHERE v.status = 'pending' AND u.is_permanently_banned = 0
                ORDER BY v.created_at ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def review_verification(
        self,
        verification_id: int,
        approved: bool,
        admin_tg_id: int,
        note: str = "",
    ) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        new_status = "approved" if approved else "rejected"
        role = self.get_admin_role(admin_tg_id)
        with self.connect() as conn:
            row = conn.execute(
                "SELECT user_id, status FROM verifications WHERE id = ?",
                (verification_id,),
            ).fetchone()
            if not row:
                return None
            user_id = row["user_id"]
            conn.execute(
                """
                UPDATE verifications
                SET status = ?, reviewed_by_admin_tg_id = ?, review_note = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (new_status, admin_tg_id, note, now, verification_id),
            )
            conn.execute(
                """
                UPDATE users
                SET verification_status = ?, verification_note = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_status, note, now, user_id),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=admin_tg_id,
                actor_role=role,
                action=f"verification_{new_status}",
                target_user_id=user_id,
                previous_status=row["status"],
                new_status=new_status,
                reason=note,
            )
        return self.get_user_by_id(user_id)

    def clear_user_media(
        self,
        actor_tg_id: int,
        target_user_id: int,
        clear_photo: bool = True,
        clear_video: bool = True,
    ) -> bool:
        now = utc_now_iso()
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE id = ?", (target_user_id,)
            ).fetchone()
            if not row:
                return False
            if clear_photo:
                conn.execute(
                    "UPDATE users SET photo_file_id = NULL, updated_at = ? WHERE id = ?",
                    (now, target_user_id),
                )
            if clear_video:
                conn.execute(
                    "UPDATE verifications SET video_file_id = '', file_size = 0 WHERE user_id = ?",
                    (target_user_id,),
                )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role or "user",
                action="user_media_cleared",
                target_user_id=target_user_id,
                reason=f"photo={clear_photo}, video={clear_video}",
            )
        return True

    def purge_completed_verification_media(self, actor_tg_id: int) -> int:
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            cur = conn.execute(
                """
                UPDATE verifications
                SET video_file_id = '', file_size = 0
                WHERE status IN ('approved', 'rejected')
                  AND video_file_id != ''
                """
            )
            count = int(cur.rowcount or 0)
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="verification_media_purged",
                reason=f"Cleared {count} reviewed verification file_id reference(s)",
            )
        return count

    def get_media_storage_stats(self) -> Dict[str, int]:
        with self.connect() as conn:
            photos = conn.execute(
                "SELECT COUNT(*) FROM users WHERE photo_file_id IS NOT NULL AND photo_file_id != ''"
            ).fetchone()[0]
            videos_active = conn.execute(
                "SELECT COUNT(*) FROM verifications WHERE video_file_id != ''"
            ).fetchone()[0]
            videos_reviewed = conn.execute(
                "SELECT COUNT(*) FROM verifications WHERE status IN ('approved', 'rejected') AND video_file_id != ''"
            ).fetchone()[0]
        return {
            "photo_refs": int(photos),
            "video_refs": int(videos_active),
            "purgeable_video_refs": int(videos_reviewed),
        }

    # ---------------- Discovery, Manual Matchmaking & Mutual Likes ----------------

    def get_next_discovery_candidate(
        self, viewer_id: int, include_passed: bool = False
    ) -> Optional[Dict[str, Any]]:
        viewer = self.get_user_by_id(viewer_id)
        if not viewer:
            return None
        plat = self.get_platform_settings()
        require_verified = plat.get("require_verified_for_discovery", "1") == "1"
        if (
            not viewer["registration_complete"]
            or (require_verified and viewer["verification_status"] != "approved")
            or viewer["is_suspended"]
            or viewer["is_permanently_banned"]
            or viewer["under_safety_restriction"]
        ):
            return None

        vip_boost_enabled = plat.get("allow_vip_priority_boost", "1") == "1"
        intelligent_matching = plat.get("intelligent_matching_enabled", "1") == "1"
        viewer_purposes = set(viewer.get("purposes") or [])
        viewer_interests = {
            str(x).strip().lower() for x in (viewer.get("interests") or []) if str(x).strip()
        }
        excluded_actions = "('like', 'dislike')" if include_passed else "('like', 'dislike', 'pass')"
        ver_clause = "AND verification_status = 'approved'" if require_verified else ""

        with self.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM users
                WHERE id != ?
                  AND registration_complete = 1
                  {ver_clause}
                  AND is_suspended = 0
                  AND is_permanently_banned = 0
                  AND under_safety_restriction = 0
                  AND is_dormant = 0
                  AND hidden_from_discovery = 0
                  AND user_hidden_profile = 0
                  AND age BETWEEN ? AND ?
                  AND id NOT IN (
                      SELECT target_id FROM swipes
                      WHERE swiper_id = ? AND action IN {excluded_actions}
                  )
                  AND id NOT IN (SELECT blocked_id FROM blocks WHERE blocker_id = ?)
                  AND id NOT IN (SELECT blocker_id FROM blocks WHERE blocked_id = ?)
                ORDER BY last_active_at DESC
                LIMIT 200
                """,
                (
                    viewer_id,
                    viewer["min_pref_age"],
                    viewer["max_pref_age"],
                    viewer_id,
                    viewer_id,
                    viewer_id,
                ),
            ).fetchall()

        # Hard eligibility only below this point (unchanged from the
        # original implementation): reciprocal age acceptance, reciprocal
        # gender-preference acceptance, and (legacy, non-engine mode only)
        # a purpose-overlap requirement. Safety/verification/block/ban
        # checks already happened in the SQL above and are authoritative.
        eligible: List[Dict[str, Any]] = []
        for row in rows:
            candidate = self._row_to_user(row)
            assert candidate is not None
            if not (candidate["min_pref_age"] <= viewer["age"] <= candidate["max_pref_age"]):
                continue
            if not _gender_matches_interest(candidate["gender"] or "", viewer["interested_in"] or ""):
                continue
            if not _gender_matches_interest(viewer["gender"] or "", candidate["interested_in"] or ""):
                continue
            if not intelligent_matching:
                candidate_purposes = set(candidate.get("purposes") or [])
                overlap = len(viewer_purposes.intersection(candidate_purposes))
                if viewer_purposes and candidate_purposes and overlap == 0:
                    continue
            eligible.append(candidate)

        if not eligible:
            if not include_passed:
                return self.get_next_discovery_candidate(viewer_id, include_passed=True)
            return None

        if not intelligent_matching:
            # Legacy scoring path, preserved behind a platform-settings
            # kill switch in case the new engine needs to be rolled back.
            scored: List[Tuple[float, Dict[str, Any]]] = []
            for candidate in eligible:
                candidate_purposes = set(candidate.get("purposes") or [])
                overlap = len(viewer_purposes.intersection(candidate_purposes))
                cand_interests = {
                    str(x).strip().lower()
                    for x in (candidate.get("interests") or [])
                    if str(x).strip()
                }
                hobby_overlap = len(viewer_interests.intersection(cand_interests))
                vip_priority = 100.0 if (vip_boost_enabled and candidate["is_vip_active"]) else 0.0
                score = (
                    vip_priority
                    + min(overlap, 3) * 10.0
                    + min(hobby_overlap, 3) * 3.0
                    + random.uniform(0.0, 6.0)
                )
                scored.append((score, candidate))
            scored.sort(key=lambda item: item[0], reverse=True)
            return scored[0][1]

        diversity = DiversityConfig(
            core_ratio=float(plat.get("discovery_core_ratio", "0.70")),
            complementary_ratio=float(plat.get("discovery_complementary_ratio", "0.20")),
            exploration_ratio=float(plat.get("discovery_exploration_ratio", "0.10")),
        )
        ranked = rank_candidates(
            viewer,
            eligible,
            diversity=diversity,
            vip_boost_enabled=vip_boost_enabled,
        )
        if not ranked:
            return None
        top_candidate, top_result, _rank_score = ranked[0]
        self._cache_compatibility_scores(
            viewer_id, [(top_candidate["id"], top_result.to_dict())]
        )
        return top_candidate

    def _cache_compatibility_scores(
        self, viewer_id: int, pairs: List[Tuple[int, Dict[str, Any]]]
    ) -> None:
        now = utc_now_iso()
        with self.connect() as conn:
            for candidate_id, score_dict in pairs:
                conn.execute(
                    """
                    INSERT INTO compatibility_cache
                        (viewer_id, candidate_id, engine_version, score_json, computed_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(viewer_id, candidate_id) DO UPDATE SET
                        engine_version = excluded.engine_version,
                        score_json = excluded.score_json,
                        computed_at = excluded.computed_at
                    """,
                    (viewer_id, candidate_id, ENGINE_VERSION, json.dumps(score_dict), now),
                )

    def get_cached_compatibility(
        self, viewer_id: int, candidate_id: int
    ) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT score_json, engine_version FROM compatibility_cache
                WHERE viewer_id = ? AND candidate_id = ?
                """,
                (viewer_id, candidate_id),
            ).fetchone()
        if not row or row["engine_version"] != ENGINE_VERSION:
            return None
        try:
            return json.loads(row["score_json"])
        except json.JSONDecodeError:
            return None

    def get_match_explanation(
        self, viewer_id: int, candidate_id: int
    ) -> Optional[Dict[str, Any]]:
        """Explainable compatibility between two users, used for the
        "why this match?" view. Computes fresh (and caches) if not already
        cached from the last discovery ranking pass."""
        cached = self.get_cached_compatibility(viewer_id, candidate_id)
        if cached is not None:
            return cached
        viewer = self.get_user_by_id(viewer_id)
        candidate = self.get_user_by_id(candidate_id)
        if not viewer or not candidate:
            return None
        from services.matching_engine import compute_compatibility

        result = compute_compatibility(viewer, candidate).to_dict()
        self._cache_compatibility_scores(viewer_id, [(candidate_id, result)])
        return result

    def search_manual_candidates(
        self,
        viewer_id: int,
        min_age: Optional[int] = None,
        max_age: Optional[int] = None,
        gender: Optional[str] = None,
        city: Optional[str] = None,
        purpose: Optional[str] = None,
        interest: Optional[str] = None,
        verified_only: bool = True,
        recent_days: Optional[int] = None,
        vip_only: bool = False,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Manual matchmaking search respecting reciprocal preferences, safety holds, blocks, and consent."""
        viewer = self.get_user_by_id(viewer_id)
        if (
            not viewer
            or viewer["is_suspended"]
            or viewer["is_permanently_banned"]
            or viewer["under_safety_restriction"]
        ):
            return []

        eff_min_age = max(18, min_age if min_age is not None else viewer["min_pref_age"])
        eff_max_age = min(99, max_age if max_age is not None else viewer["max_pref_age"])

        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM users
                WHERE id != ?
                  AND registration_complete = 1
                  AND is_suspended = 0
                  AND is_permanently_banned = 0
                  AND under_safety_restriction = 0
                  AND is_dormant = 0
                  AND hidden_from_discovery = 0
                  AND user_hidden_profile = 0
                  AND age BETWEEN ? AND ?
                  AND id NOT IN (SELECT target_id FROM swipes WHERE swiper_id = ? AND action = 'dislike')
                  AND id NOT IN (SELECT blocked_id FROM blocks WHERE blocker_id = ?)
                  AND id NOT IN (SELECT blocker_id FROM blocks WHERE blocked_id = ?)
                ORDER BY last_active_at DESC
                LIMIT 200
                """,
                (viewer_id, eff_min_age, eff_max_age, viewer_id, viewer_id, viewer_id),
            ).fetchall()

        results: List[Tuple[int, str, Dict[str, Any]]] = []
        now_dt = datetime.now(timezone.utc)
        for r in rows:
            cand = self._row_to_user(r)
            assert cand is not None
            if verified_only and cand["verification_status"] != "approved":
                continue
            if not (cand["min_pref_age"] <= (viewer["age"] or 18) <= cand["max_pref_age"]):
                continue
            if gender and cand["gender"] != gender:
                continue
            if not _gender_matches_interest(cand["gender"] or "", viewer["interested_in"] or "everyone"):
                continue
            if not _gender_matches_interest(viewer["gender"] or "", cand["interested_in"] or "everyone"):
                continue
            if city and city.strip().lower() not in (cand["city"] or "").lower():
                continue
            if purpose and purpose not in (cand.get("purposes") or []):
                continue
            if interest:
                interests_lower = [i.lower() for i in (cand.get("interests") or [])]
                if not any(interest.strip().lower() in i for i in interests_lower):
                    continue
            if recent_days is not None:
                dt = parse_utc(cand["last_active_at"])
                if not dt or (now_dt - dt) > timedelta(days=recent_days):
                    continue
            if vip_only and not cand["is_vip_active"]:
                continue

            vip_rank = 1 if cand["is_vip_active"] else 0
            results.append((vip_rank, cand["last_active_at"], cand))

        results.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [item[2] for item in results[:limit]]

    def get_outgoing_likes(self, user_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT u.* FROM swipes s
                JOIN users u ON u.id = s.target_id
                WHERE s.swiper_id = ? AND s.action = 'like'
                  AND u.is_suspended = 0
                  AND u.is_permanently_banned = 0
                  AND u.under_safety_restriction = 0
                  AND u.id NOT IN (SELECT blocked_id FROM blocks WHERE blocker_id = ?)
                  AND u.id NOT IN (SELECT blocker_id FROM blocks WHERE blocked_id = ?)
                ORDER BY s.created_at DESC
                """,
                (user_id, user_id, user_id),
            ).fetchall()
        return [self._row_to_user(r) for r in rows if r is not None]  # type: ignore[misc]

    def get_mutual_likes(self, user_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT u.*, m.id AS match_id
                FROM swipes s1
                JOIN swipes s2 ON s1.swiper_id = s2.target_id AND s1.target_id = s2.swiper_id
                JOIN users u ON u.id = s1.target_id
                LEFT JOIN matches m ON m.user_a_id = MIN(s1.swiper_id, s1.target_id)
                                   AND m.user_b_id = MAX(s1.swiper_id, s1.target_id)
                WHERE s1.swiper_id = ?
                  AND s1.action = 'like'
                  AND s2.action = 'like'
                  AND u.is_suspended = 0
                  AND u.is_permanently_banned = 0
                  AND u.under_safety_restriction = 0
                  AND u.hidden_from_discovery = 0
                  AND u.user_hidden_profile = 0
                  AND u.id NOT IN (SELECT blocked_id FROM blocks WHERE blocker_id = ?)
                  AND u.id NOT IN (SELECT blocker_id FROM blocks WHERE blocked_id = ?)
                ORDER BY s1.created_at DESC
                """,
                (user_id, user_id, user_id),
            ).fetchall()
        out = []
        for r in rows:
            u = self._row_to_user(r)
            if u:
                out.append(u)
        return out

    def record_swipe(
        self, swiper_id: int, target_id: int, action: str
    ) -> Tuple[bool, Optional[int]]:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO swipes (swiper_id, target_id, action, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(swiper_id, target_id) DO UPDATE SET
                    action = excluded.action,
                    created_at = excluded.created_at
                """,
                (swiper_id, target_id, action, now),
            )
            if action != "like":
                return False, None

            reciprocal = conn.execute(
                "SELECT 1 FROM swipes WHERE swiper_id = ? AND target_id = ? AND action = 'like'",
                (target_id, swiper_id),
            ).fetchone()
            if not reciprocal:
                return False, None

            return self._create_match_conn(conn, swiper_id, target_id)

    def _create_match_conn(
        self, conn: sqlite3.Connection, user1_id: int, user2_id: int
    ) -> Tuple[bool, Optional[int]]:
        user_a, user_b = min(user1_id, user2_id), max(user1_id, user2_id)
        existing_match = conn.execute(
            "SELECT id, is_active FROM matches WHERE user_a_id = ? AND user_b_id = ?",
            (user_a, user_b),
        ).fetchone()
        if existing_match:
            if not existing_match["is_active"]:
                conn.execute(
                    "UPDATE matches SET is_active = 1 WHERE id = ?",
                    (existing_match["id"],),
                )
            return False, int(existing_match["id"])

        cur = conn.execute(
            "INSERT INTO matches (user_a_id, user_b_id, is_active, created_at) VALUES (?, ?, 1, ?)",
            (user_a, user_b, utc_now_iso()),
        )
        return True, int(cur.lastrowid)

    # ---------------- Consent-Based Match Recommendations (Manual & AI) ----------------

    def create_match_recommendation(
        self,
        user_a_id: int,
        user_b_id: int,
        source: str,
        estimated_score: int,
        explanation: str,
        shared_interests: List[str],
        purpose_compatibility: str,
        incompatibilities: str,
        mutual_like: bool,
        suggested_intro: str,
    ) -> int:
        a, b = min(user_a_id, user_b_id), max(user_a_id, user_b_id)
        now = utc_now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO match_recommendations (
                    user_a_id, user_b_id, source, estimated_score, explanation,
                    shared_interests_json, purpose_compatibility, incompatibilities,
                    mutual_like, suggested_intro, admin_status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (
                    a,
                    b,
                    source,
                    estimated_score,
                    explanation,
                    json.dumps(shared_interests),
                    purpose_compatibility,
                    incompatibilities,
                    1 if mutual_like else 0,
                    suggested_intro,
                    now,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def get_pending_recommendations(self, limit: int = 10) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT r.*,
                       ua.display_name AS user_a_name, ua.age AS user_a_age, ua.city AS user_a_city,
                       ub.display_name AS user_b_name, ub.age AS user_b_age, ub.city AS user_b_city
                FROM match_recommendations r
                JOIN users ua ON ua.id = r.user_a_id
                JOIN users ub ON ub.id = r.user_b_id
                WHERE r.admin_status = 'pending'
                ORDER BY r.estimated_score DESC, r.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_recommendation(self, rec_id: int) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM match_recommendations WHERE id = ?", (rec_id,)
            ).fetchone()
        return dict(row) if row else None

    def admin_review_recommendation(
        self, rec_id: int, approved: bool, admin_tg_id: int
    ) -> Optional[Dict[str, Any]]:
        if not self.has_admin_capability(admin_tg_id, "matchmaking"):
            return None
        role = self.get_admin_role(admin_tg_id)
        now = utc_now_iso()
        new_status = "approved" if approved else "rejected"
        with self.connect() as conn:
            rec = conn.execute(
                "SELECT * FROM match_recommendations WHERE id = ?", (rec_id,)
            ).fetchone()
            if not rec or rec["admin_status"] != "pending":
                return None
            if approved:
                if self.is_blocked_either_way(rec["user_a_id"], rec["user_b_id"]):
                    return None
                ua = self.get_user_by_id(rec["user_a_id"])
                ub = self.get_user_by_id(rec["user_b_id"])
                if (
                    not ua
                    or not ub
                    or ua["is_suspended"]
                    or ub["is_suspended"]
                    or ua["is_permanently_banned"]
                    or ub["is_permanently_banned"]
                    or ua["under_safety_restriction"]
                    or ub["under_safety_restriction"]
                ):
                    return None
            conn.execute(
                """
                UPDATE match_recommendations
                SET admin_status = ?, reviewed_by_tg_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_status, admin_tg_id, now, rec_id),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=admin_tg_id,
                actor_role=role,
                action=f"recommendation_{new_status}",
                target_user_id=rec["user_a_id"],
                previous_status="pending",
                new_status=new_status,
                reason=f"Pair #{rec['user_a_id']} & #{rec['user_b_id']} ({rec['source']})",
            )
        return self.get_recommendation(rec_id)

    def respond_recommendation_consent(
        self, rec_id: int, user_id: int, accept: bool
    ) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        decision = "accepted" if accept else "declined"
        with self.connect() as conn:
            rec = conn.execute(
                "SELECT * FROM match_recommendations WHERE id = ?", (rec_id,)
            ).fetchone()
            if not rec or rec["admin_status"] != "approved":
                return None
            if user_id == rec["user_a_id"]:
                conn.execute(
                    "UPDATE match_recommendations SET user_a_consent = ?, updated_at = ? WHERE id = ?",
                    (decision, now, rec_id),
                )
            elif user_id == rec["user_b_id"]:
                conn.execute(
                    "UPDATE match_recommendations SET user_b_consent = ?, updated_at = ? WHERE id = ?",
                    (decision, now, rec_id),
                )
            else:
                return None

            updated = conn.execute(
                "SELECT * FROM match_recommendations WHERE id = ?", (rec_id,)
            ).fetchone()
            if (
                updated
                and updated["user_a_consent"] == "accepted"
                and updated["user_b_consent"] == "accepted"
                and not updated["resulting_match_id"]
            ):
                _, match_id = self._create_match_conn(
                    conn, updated["user_a_id"], updated["user_b_id"]
                )
                conn.execute(
                    "UPDATE match_recommendations SET resulting_match_id = ?, updated_at = ? WHERE id = ?",
                    (match_id, now, rec_id),
                )
        return self.get_recommendation(rec_id)

    # ---------------- Messaging Relay, Message Requests & Emergency Controls ----------------

    def can_user_send_message_request(self, sender_id: int, recipient_id: int) -> bool:
        sender = self.get_user_by_id(sender_id)
        recipient = self.get_user_by_id(recipient_id)
        if not sender or not recipient:
            return False
        if (
            sender["is_suspended"]
            or sender["is_permanently_banned"]
            or sender["under_safety_restriction"]
        ):
            return False
        if (
            recipient["is_suspended"]
            or recipient["is_permanently_banned"]
            or recipient["under_safety_restriction"]
            or recipient["messaging_paused"]
        ):
            return False
        if self.is_blocked_either_way(sender_id, recipient_id):
            return False
        return True

    def create_message_request(
        self,
        sender_id: int,
        recipient_id: int,
        media_type: str,
        text_content: Optional[str] = None,
        file_id: Optional[str] = None,
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO message_requests (
                    sender_id, recipient_id, media_type, text_content, file_id, status, created_at
                ) VALUES (?, ?, ?, ?, ?, 'pending', ?)
                """,
                (sender_id, recipient_id, media_type, text_content, file_id, utc_now_iso()),
            )
            return int(cur.lastrowid)

    def get_pending_requests_for_user(self, recipient_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT mr.*, u.display_name AS sender_name, u.age AS sender_age, u.city AS sender_city
                FROM message_requests mr
                JOIN users u ON u.id = mr.sender_id
                WHERE mr.recipient_id = ? AND mr.status = 'pending'
                  AND u.is_suspended = 0
                  AND u.is_permanently_banned = 0
                  AND u.under_safety_restriction = 0
                  AND u.id NOT IN (SELECT blocked_id FROM blocks WHERE blocker_id = ?)
                ORDER BY mr.created_at DESC
                """,
                (recipient_id, recipient_id),
            ).fetchall()
        return [dict(r) for r in rows]

    def respond_message_request(
        self, request_id: int, recipient_id: int, accept: bool
    ) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        status = "accepted" if accept else "declined"
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM message_requests WHERE id = ? AND recipient_id = ?",
                (request_id, recipient_id),
            ).fetchone()
            if not row or row["status"] != "pending":
                return None
            conn.execute(
                "UPDATE message_requests SET status = ?, responded_at = ? WHERE id = ?",
                (status, now, request_id),
            )
            updated = conn.execute(
                "SELECT * FROM message_requests WHERE id = ?", (request_id,)
            ).fetchone()
        return dict(updated) if updated else None

    def get_active_conversations(self, user_id: int) -> List[Dict[str, Any]]:
        viewer = self.get_user_by_id(user_id)
        if not viewer or viewer["is_permanently_banned"] or viewer["under_safety_restriction"]:
            return []
        conversations: List[Dict[str, Any]] = []
        with self.connect() as conn:
            match_rows = conn.execute(
                """
                SELECT m.id AS ref_id, 'match' AS conv_type, m.created_at,
                       CASE WHEN m.user_a_id = ? THEN u_b.id ELSE u_a.id END AS peer_id,
                       CASE WHEN m.user_a_id = ? THEN u_b.display_name ELSE u_a.display_name END AS peer_name,
                       CASE WHEN m.user_a_id = ? THEN u_b.age ELSE u_a.age END AS peer_age,
                       CASE WHEN m.user_a_id = ? THEN u_b.city ELSE u_a.city END AS peer_city
                FROM matches m
                JOIN users u_a ON u_a.id = m.user_a_id
                JOIN users u_b ON u_b.id = m.user_b_id
                WHERE m.is_active = 1
                  AND (m.user_a_id = ? OR m.user_b_id = ?)
                  AND u_a.is_suspended = 0 AND u_b.is_suspended = 0
                  AND u_a.is_permanently_banned = 0 AND u_b.is_permanently_banned = 0
                  AND u_a.under_safety_restriction = 0 AND u_b.under_safety_restriction = 0
                """,
                (user_id, user_id, user_id, user_id, user_id, user_id),
            ).fetchall()
            for r in match_rows:
                if not self.is_blocked_either_way(user_id, r["peer_id"]):
                    conversations.append(dict(r))

            req_rows = conn.execute(
                """
                SELECT mr.id AS ref_id, 'request' AS conv_type, mr.responded_at AS created_at,
                       CASE WHEN mr.sender_id = ? THEN u_r.id ELSE u_s.id END AS peer_id,
                       CASE WHEN mr.sender_id = ? THEN u_r.display_name ELSE u_s.display_name END AS peer_name,
                       CASE WHEN mr.sender_id = ? THEN u_r.age ELSE u_s.age END AS peer_age,
                       CASE WHEN mr.sender_id = ? THEN u_r.city ELSE u_s.city END AS peer_city
                FROM message_requests mr
                JOIN users u_s ON u_s.id = mr.sender_id
                JOIN users u_r ON u_r.id = mr.recipient_id
                WHERE mr.status = 'accepted'
                  AND (mr.sender_id = ? OR mr.recipient_id = ?)
                  AND u_s.is_suspended = 0 AND u_r.is_suspended = 0
                  AND u_s.is_permanently_banned = 0 AND u_r.is_permanently_banned = 0
                  AND u_s.under_safety_restriction = 0 AND u_r.under_safety_restriction = 0
                """,
                (user_id, user_id, user_id, user_id, user_id, user_id),
            ).fetchall()
            seen_peers = {c["peer_id"] for c in conversations}
            for r in req_rows:
                if r["peer_id"] not in seen_peers and not self.is_blocked_either_way(
                    user_id, r["peer_id"]
                ):
                    conversations.append(dict(r))
                    seen_peers.add(r["peer_id"])
        return conversations

    def can_relay_between(
        self, sender_id: int, conv_type: str, ref_id: int
    ) -> Optional[Dict[str, Any]]:
        sender = self.get_user_by_id(sender_id)
        if (
            not sender
            or sender["is_suspended"]
            or sender["is_permanently_banned"]
            or sender["under_safety_restriction"]
        ):
            return None
        with self.connect() as conn:
            if conv_type == "match":
                row = conn.execute(
                    "SELECT * FROM matches WHERE id = ? AND is_active = 1", (ref_id,)
                ).fetchone()
                if not row or sender_id not in (row["user_a_id"], row["user_b_id"]):
                    return None
                peer_id = row["user_b_id"] if row["user_a_id"] == sender_id else row["user_a_id"]
            elif conv_type == "request":
                row = conn.execute(
                    "SELECT * FROM message_requests WHERE id = ? AND status = 'accepted'",
                    (ref_id,),
                ).fetchone()
                if not row or sender_id not in (row["sender_id"], row["recipient_id"]):
                    return None
                peer_id = row["recipient_id"] if row["sender_id"] == sender_id else row["sender_id"]
            else:
                return None

        if self.is_blocked_either_way(sender_id, peer_id):
            return None
        peer = self.get_user_by_id(peer_id)
        if (
            not peer
            or peer["is_suspended"]
            or peer["is_permanently_banned"]
            or peer["under_safety_restriction"]
            or peer["messaging_paused"]
        ):
            return None
        return peer

    @staticmethod
    def get_direct_telegram_contact(user: Dict[str, Any]) -> Tuple[str, str]:
        """Build a clickable Telegram DM URL and human-readable label for a matched user."""
        raw_username = (user.get("telegram_username") or "").lstrip("@").strip()
        if raw_username:
            return f"https://t.me/{raw_username}", f"@{raw_username}"
        return f"tg://user?id={user['telegram_id']}", user.get("display_name") or "Telegram"

    def has_shared_telegram_contact(
        self, sharer_user_id: int, conv_type: str, ref_id: int
    ) -> bool:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT 1 FROM direct_contact_shares
                WHERE conv_type = ? AND ref_id = ? AND sharer_user_id = ?
                """,
                (conv_type, ref_id, sharer_user_id),
            ).fetchone()
        return row is not None

    def share_telegram_contact(
        self, sharer_user_id: int, conv_type: str, ref_id: int
    ) -> Optional[Dict[str, Any]]:
        peer = self.can_relay_between(sharer_user_id, conv_type, ref_id)
        if not peer:
            return None
        mode = self.get_platform_settings().get("match_contact_mode", "consent")
        if mode == "relay_only":
            return {"allowed": False, "mode": mode}
        sharer = self.get_user_by_id(sharer_user_id)
        if not sharer:
            return None
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO direct_contact_shares (
                    conv_type, ref_id, sharer_user_id, recipient_user_id, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (conv_type, ref_id, sharer_user_id, peer["id"], utc_now_iso()),
            )
        sharer_url, sharer_handle = self.get_direct_telegram_contact(sharer)
        peer_shared = self.has_shared_telegram_contact(peer["id"], conv_type, ref_id)
        peer_url, peer_handle = self.get_direct_telegram_contact(peer)
        return {
            "allowed": True,
            "mode": mode,
            "sharer": sharer,
            "sharer_url": sharer_url,
            "sharer_handle": sharer_handle,
            "peer": peer,
            "peer_also_shared": peer_shared or mode == "direct",
            "peer_url": peer_url if (peer_shared or mode == "direct") else None,
            "peer_handle": peer_handle if (peer_shared or mode == "direct") else None,
        }

    def get_visible_peer_telegram_contact(
        self, viewer_user_id: int, conv_type: str, ref_id: int
    ) -> Optional[Dict[str, str]]:
        peer = self.can_relay_between(viewer_user_id, conv_type, ref_id)
        if not peer:
            return None
        mode = self.get_platform_settings().get("match_contact_mode", "consent")
        if mode == "relay_only":
            return None
        if mode == "direct" or self.has_shared_telegram_contact(peer["id"], conv_type, ref_id):
            url, handle = self.get_direct_telegram_contact(peer)
            return {
                "url": url,
                "handle": handle,
                "peer_name": peer.get("display_name") or "Member",
            }
        return None

    def record_relay_message(
        self,
        conv_type: str,
        ref_id: int,
        sender_id: int,
        recipient_id: int,
        media_type: str,
        text_content: Optional[str] = None,
        file_id: Optional[str] = None,
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO relay_messages (
                    conversation_type, conversation_ref_id, sender_id, recipient_id,
                    media_type, text_content, file_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    conv_type,
                    ref_id,
                    sender_id,
                    recipient_id,
                    media_type,
                    text_content,
                    file_id,
                    utc_now_iso(),
                ),
            )
            return int(cur.lastrowid)

    def get_relay_history_between(
        self, user_a_id: int, user_b_id: int, limit: int = 20
    ) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM relay_messages
                WHERE (sender_id = ? AND recipient_id = ?)
                   OR (sender_id = ? AND recipient_id = ?)
                ORDER BY id DESC LIMIT ?
                """,
                (user_a_id, user_b_id, user_b_id, user_a_id, limit),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    # Emergency User Safety Controls (Section 25H)

    def toggle_messaging_paused(self, telegram_id: int) -> Optional[bool]:
        user = self.get_user_by_tg_id(telegram_id)
        if not user:
            return None
        new_val = 0 if user.get("messaging_paused") else 1
        self.update_user_fields(telegram_id, messaging_paused=new_val)
        return bool(new_val)

    def toggle_hidden_profile(self, telegram_id: int) -> Optional[bool]:
        user = self.get_user_by_tg_id(telegram_id)
        if not user:
            return None
        new_val = 0 if user.get("user_hidden_profile") else 1
        self.update_user_fields(telegram_id, user_hidden_profile=new_val)
        return bool(new_val)

    def cancel_all_pending_requests(self, user_id: int) -> int:
        now = utc_now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                """
                UPDATE message_requests
                SET status = 'cancelled', responded_at = ?
                WHERE (sender_id = ? OR recipient_id = ?) AND status = 'pending'
                """,
                (now, user_id, user_id),
            )
            return int(cur.rowcount)

    # ---------------- Blocking ----------------

    def is_blocked_either_way(self, user_a_id: int, user_b_id: int) -> bool:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT 1 FROM blocks
                WHERE (blocker_id = ? AND blocked_id = ?)
                   OR (blocker_id = ? AND blocked_id = ?)
                """,
                (user_a_id, user_b_id, user_b_id, user_a_id),
            ).fetchone()
        return row is not None

    def create_block(self, blocker_id: int, blocked_id: int) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO blocks (blocker_id, blocked_id, created_at) VALUES (?, ?, ?)",
                (blocker_id, blocked_id, utc_now_iso()),
            )
            user_a, user_b = min(blocker_id, blocked_id), max(blocker_id, blocked_id)
            conn.execute(
                "UPDATE matches SET is_active = 0 WHERE user_a_id = ? AND user_b_id = ?",
                (user_a, user_b),
            )
            conn.execute(
                """
                UPDATE message_requests
                SET status = 'declined', responded_at = ?
                WHERE ((sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?))
                  AND status = 'pending'
                """,
                (utc_now_iso(), blocker_id, blocked_id, blocked_id, blocker_id),
            )
            conn.execute(
                """
                DELETE FROM direct_contact_shares
                WHERE (sharer_user_id = ? AND recipient_user_id = ?)
                   OR (sharer_user_id = ? AND recipient_user_id = ?)
                """,
                (blocker_id, blocked_id, blocked_id, blocker_id),
            )

    def remove_block(self, blocker_id: int, blocked_id: int) -> None:
        with self.connect() as conn:
            conn.execute(
                "DELETE FROM blocks WHERE blocker_id = ? AND blocked_id = ?",
                (blocker_id, blocked_id),
            )

    def get_blocked_users(self, blocker_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT u.id, u.display_name, u.age, u.city, b.created_at AS blocked_at
                FROM blocks b
                JOIN users u ON u.id = b.blocked_id
                WHERE b.blocker_id = ?
                ORDER BY b.created_at DESC
                """,
                (blocker_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ---------------- Section 25: Safety Reporting, Evidence, Underage, Bans & Appeals ----------------

    def check_report_eligibility(
        self, reporter_id: int, reported_id: int, category: str
    ) -> Tuple[bool, str]:
        """Prevents spam / duplicate / coordinated false-report abuse without silencing real users."""
        now_dt = datetime.now(timezone.utc)
        cutoff_24h = (now_dt - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
        with self.connect() as conn:
            recent_count = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE reporter_id = ? AND created_at >= ?",
                (reporter_id, cutoff_24h),
            ).fetchone()[0]
            if recent_count >= settings.report_rate_limit_24h:
                conn.execute(
                    "INSERT INTO reporter_abuse_logs (reporter_id, reason, created_at) VALUES (?, ?, ?)",
                    (reporter_id, f"Exceeded {settings.report_rate_limit_24h} reports in 24h", utc_now_iso()),
                )
                return False, "rate_limited"

            dup = conn.execute(
                """
                SELECT id FROM reports
                WHERE reporter_id = ? AND reported_id = ? AND category = ?
                  AND status IN ('pending', 'under_investigation')
                  AND created_at >= ?
                """,
                (reporter_id, reported_id, category, cutoff_24h),
            ).fetchone()
            if dup:
                return False, "duplicate"

            unsub_count = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE reporter_id = ? AND status = 'unsubstantiated'",
                (reporter_id,),
            ).fetchone()[0]
            if unsub_count >= 3:
                conn.execute(
                    "INSERT INTO reporter_abuse_logs (reporter_id, reason, created_at) VALUES (?, ?, ?)",
                    (reporter_id, f"{unsub_count} unsubstantiated reports pattern", utc_now_iso()),
                )
        return True, "ok"

    def submit_safety_report(
        self,
        reporter_id: int,
        reported_id: int,
        category: str,
        reason: str,
        evidence_items: Optional[List[Dict[str, Any]]] = None,
        conversation_ref: Optional[str] = None,
        block_reported: bool = True,
    ) -> Dict[str, Any]:
        now_dt = datetime.now(timezone.utc)
        now = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        retention_days = int(
            self.get_platform_settings().get(
                "evidence_retention_days", str(settings.evidence_retention_days)
            )
        )
        expires_at = (now_dt + timedelta(days=retention_days)).strftime("%Y-%m-%d %H:%M:%S")
        severity = compute_report_severity(category)
        is_underage = 1 if category == "underage" else 0
        report_ref = f"ZOD-REP-{now_dt.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"

        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO reports (
                    report_ref, reporter_id, reported_id, category, severity, reason,
                    conversation_ref, is_underage_flag, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    report_ref,
                    reporter_id,
                    reported_id,
                    category,
                    severity,
                    reason,
                    conversation_ref,
                    is_underage,
                    now,
                ),
            )
            report_id = int(cur.lastrowid)

            for item in evidence_items or []:
                conn.execute(
                    """
                    INSERT INTO report_evidence (
                        report_id, evidence_type, file_id, text_content, forwarded_meta, created_at, expires_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        report_id,
                        item.get("evidence_type", "text"),
                        item.get("file_id"),
                        item.get("text_content"),
                        item.get("forwarded_meta"),
                        now,
                        expires_at,
                    ),
                )

            # Section 25C: Immediate temporary protective restriction for urgent underage report
            if is_underage:
                conn.execute(
                    """
                    UPDATE users
                    SET under_safety_restriction = 1,
                        restriction_reason = 'Urgent underage age-verification review pending',
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (now, reported_id),
                )
                self._write_audit_conn(
                    conn,
                    actor_tg_id=None,
                    actor_role="system",
                    action="underage_urgent_restriction",
                    target_user_id=reported_id,
                    previous_status="active",
                    new_status="under_safety_restriction",
                    reason=f"Triggered by report {report_ref}",
                )

            # Block reported user immediately if requested so reporter receives zero further contact
            if block_reported:
                conn.execute(
                    "INSERT OR IGNORE INTO blocks (blocker_id, blocked_id, created_at) VALUES (?, ?, ?)",
                    (reporter_id, reported_id, now),
                )
                ua, ub = min(reporter_id, reported_id), max(reporter_id, reported_id)
                conn.execute(
                    "UPDATE matches SET is_active = 0 WHERE user_a_id = ? AND user_b_id = ?",
                    (ua, ub),
                )

            self._write_audit_conn(
                conn,
                actor_tg_id=None,
                actor_role="member",
                action="safety_report_submitted",
                target_user_id=reported_id,
                new_status=severity,
                reason=f"{report_ref} ({category})",
            )

        return {
            "id": report_id,
            "report_ref": report_ref,
            "severity": severity,
            "is_underage_flag": bool(is_underage),
            "evidence_count": len(evidence_items or []),
            "created_at": now,
        }

    def add_report_evidence(
        self,
        report_id: int,
        evidence_type: str,
        file_id: Optional[str] = None,
        text_content: Optional[str] = None,
        forwarded_meta: Optional[str] = None,
    ) -> int:
        now_dt = datetime.now(timezone.utc)
        retention_days = int(
            self.get_platform_settings().get(
                "evidence_retention_days", str(settings.evidence_retention_days)
            )
        )
        expires_at = (now_dt + timedelta(days=retention_days)).strftime("%Y-%m-%d %H:%M:%S")
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO report_evidence (
                    report_id, evidence_type, file_id, text_content, forwarded_meta, created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report_id,
                    evidence_type,
                    file_id,
                    text_content,
                    forwarded_meta,
                    now_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    expires_at,
                ),
            )
            return int(cur.lastrowid)

    def get_safety_queue(
        self,
        severity_filter: Optional[str] = None,
        status_filter: Optional[str] = "open_only",
        search: str = "",
        limit: int = 15,
    ) -> List[Dict[str, Any]]:
        clauses = ["1=1"]
        params: List[Any] = []
        if status_filter == "open_only":
            clauses.append("r.status IN ('pending', 'under_investigation')")
        elif status_filter and status_filter != "all":
            clauses.append("r.status = ?")
            params.append(status_filter)

        if severity_filter and severity_filter in ("urgent", "high", "normal"):
            clauses.append("r.severity = ?")
            params.append(severity_filter)

        if search.strip():
            s = search.strip()
            clauses.append(
                "(r.report_ref LIKE ? OR CAST(r.reported_id AS TEXT) = ? OR CAST(r.reporter_id AS TEXT) = ? OR rep.display_name LIKE ?)"
            )
            params.extend([f"%{s}%", s, s, f"%{s}%"])

        with self.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT r.*,
                       rep.display_name AS reported_name,
                       rep.age AS reported_age,
                       rep.city AS reported_city,
                       rep.is_suspended AS reported_suspended,
                       rep.is_permanently_banned AS reported_banned,
                       rep.under_safety_restriction AS reported_restricted,
                       rer.display_name AS reporter_name,
                       (SELECT COUNT(*) FROM report_evidence e WHERE e.report_id = r.id AND e.is_deleted = 0) AS evidence_count
                FROM reports r
                JOIN users rep ON rep.id = r.reported_id
                JOIN users rer ON rer.id = r.reporter_id
                WHERE {' AND '.join(clauses)}
                ORDER BY
                    CASE r.severity WHEN 'urgent' THEN 3 WHEN 'high' THEN 2 ELSE 1 END DESC,
                    r.created_at ASC
                LIMIT ?
                """,
                (*params, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_report_detail(self, report_id: int) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT r.*,
                       rep.display_name AS reported_name, rep.age AS reported_age,
                       rep.city AS reported_city, rep.is_suspended AS reported_suspended,
                       rep.is_permanently_banned AS reported_banned,
                       rep.under_safety_restriction AS reported_restricted,
                       rer.display_name AS reporter_name
                FROM reports r
                JOIN users rep ON rep.id = r.reported_id
                JOIN users rer ON rer.id = r.reporter_id
                WHERE r.id = ?
                """,
                (report_id,),
            ).fetchone()
            if not row:
                return None
            prior_count = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE reported_id = ? AND id != ?",
                (row["reported_id"], report_id),
            ).fetchone()[0]
            result = dict(row)
            result["prior_reports_count"] = int(prior_count)
            return result

    def get_report_evidence_for_admin(
        self, actor_tg_id: int, report_id: int
    ) -> Optional[List[Dict[str, Any]]]:
        """Confidentially retrieves evidence only for authorized safety admins, logging every access."""
        if not self.has_admin_capability(actor_tg_id, "safety"):
            return None
        role = self.get_admin_role(actor_tg_id)
        now = utc_now_iso()
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM report_evidence
                WHERE report_id = ? AND is_deleted = 0
                ORDER BY id ASC
                """,
                (report_id,),
            ).fetchall()
            items = [dict(r) for r in rows]
            conn.execute(
                """
                INSERT INTO evidence_access_logs (actor_tg_id, actor_role, report_id, evidence_id, action, created_at)
                VALUES (?, ?, ?, NULL, 'view_report_evidence_bundle', ?)
                """,
                (actor_tg_id, role, report_id, now),
            )
        return items

    def get_evidence_access_logs(self, report_id: int) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM evidence_access_logs WHERE report_id = ? ORDER BY id DESC LIMIT 30",
                (report_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def update_investigation_status(
        self,
        report_id: int,
        actor_tg_id: int,
        status: Optional[str] = None,
        note_append: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        if not self.has_admin_capability(actor_tg_id, "safety"):
            return None
        role = self.get_admin_role(actor_tg_id)
        now = utc_now_iso()
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
            if not row:
                return None
            new_status = status or row["status"]
            notes = row["investigation_notes"] or ""
            if note_append:
                entry = f"[{now} {role}:{actor_tg_id}] {note_append.strip()}"
                notes = f"{notes}\n{entry}".strip()
            reviewed_at = now if new_status in ("substantiated", "unsubstantiated", "closed") else row["reviewed_at"]
            conn.execute(
                """
                UPDATE reports
                SET status = ?, investigation_notes = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (new_status, notes, reviewed_at, report_id),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="safety_investigation_updated",
                target_user_id=row["reported_id"],
                previous_status=row["status"],
                new_status=new_status,
                reason=note_append or f"Report {row['report_ref']}",
            )
        return self.get_report_detail(report_id)

    def assign_report_case(
        self, report_id: int, actor_tg_id: int, assignee_tg_id: int
    ) -> Optional[Dict[str, Any]]:
        if not self.has_admin_capability(actor_tg_id, "safety"):
            return None
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
            if not row:
                return None
            conn.execute(
                "UPDATE reports SET assigned_to_tg_id = ?, status = 'under_investigation' WHERE id = ?",
                (assignee_tg_id, report_id),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="safety_case_assigned",
                target_user_id=row["reported_id"],
                new_status=f"assigned:{assignee_tg_id}",
                reason=row["report_ref"],
            )
        return self.get_report_detail(report_id)

    def escalate_report_case(
        self, report_id: int, actor_tg_id: int, note: str = ""
    ) -> Optional[Dict[str, Any]]:
        if not self.has_admin_capability(actor_tg_id, "safety"):
            return None
        role = self.get_admin_role(actor_tg_id)
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
            if not row:
                return None
            conn.execute(
                "UPDATE reports SET escalated_to_super_admin = 1, severity = 'urgent', status = 'under_investigation' WHERE id = ?",
                (report_id,),
            )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action="safety_case_escalated",
                target_user_id=row["reported_id"],
                new_status="escalated_to_super_admin",
                reason=note or row["report_ref"],
            )
        return self.get_report_detail(report_id)

    def apply_safety_enforcement(
        self,
        actor_tg_id: int,
        target_user_id: int,
        action: str,
        reason: str,
        report_id: Optional[int] = None,
        suppress_notification: bool = False,
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Safety enforcement actions:
          - warn
          - restrict_discovery
          - disable_messaging
          - suspend
          - clear_restrictions
          - require_verification
          - revoke_vip
          - permanent_ban (RESTRICTED to super_admin / permanent_ban capability; requires reason)
        """
        if action == "permanent_ban":
            if not self.has_admin_capability(actor_tg_id, "permanent_ban"):
                return False, "Permanent ban requires Super Administrator authorization.", None
            if not reason or len(reason.strip()) < 5:
                return False, "A written reason (5+ characters) is required for permanent banning.", None
        else:
            if not self.has_admin_capability(actor_tg_id, "safety"):
                return False, "Requires safety administrator privileges.", None

        role = self.get_admin_role(actor_tg_id)
        now = utc_now_iso()
        with self.connect() as conn:
            user = conn.execute("SELECT * FROM users WHERE id = ?", (target_user_id,)).fetchone()
            if not user:
                return False, "User not found.", None

            prev_state = (
                f"susp={user['is_suspended']},ban={user['is_permanently_banned']},rest={user['under_safety_restriction']}"
            )
            if action == "warn":
                conn.execute(
                    "UPDATE users SET warning_count = warning_count + 1, updated_at = ? WHERE id = ?",
                    (now, target_user_id),
                )
            elif action == "restrict_discovery":
                conn.execute(
                    """
                    UPDATE users
                    SET under_safety_restriction = 1, restriction_reason = ?, hidden_from_discovery = 1, updated_at = ?
                    WHERE id = ?
                    """,
                    (reason, now, target_user_id),
                )
            elif action == "disable_messaging":
                conn.execute(
                    """
                    UPDATE users
                    SET under_safety_restriction = 1, restriction_reason = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (reason or "Messaging restricted pending safety review", now, target_user_id),
                )
            elif action == "suspend":
                conn.execute(
                    "UPDATE users SET is_suspended = 1, suspension_reason = ?, updated_at = ? WHERE id = ?",
                    (reason, now, target_user_id),
                )
            elif action == "clear_restrictions":
                conn.execute(
                    """
                    UPDATE users
                    SET is_suspended = 0, suspension_reason = NULL,
                        under_safety_restriction = 0, restriction_reason = NULL,
                        hidden_from_discovery = 0, updated_at = ?
                    WHERE id = ?
                    """,
                    (now, target_user_id),
                )
            elif action == "require_verification":
                conn.execute(
                    """
                    UPDATE users
                    SET verification_status = 'rejected', verification_note = ?,
                        under_safety_restriction = 1, restriction_reason = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (reason or "Additional age/identity verification required", reason, now, target_user_id),
                )
            elif action == "revoke_vip":
                conn.execute(
                    "UPDATE users SET vip_tier = 'free', vip_expires_at = NULL, vip_suspended = 1, updated_at = ? WHERE id = ?",
                    (now, target_user_id),
                )
            elif action == "permanent_ban":
                ev_refs: List[str] = []
                if report_id:
                    ev_rows = conn.execute(
                        "SELECT id, evidence_type FROM report_evidence WHERE report_id = ? AND is_deleted = 0",
                        (report_id,),
                    ).fetchall()
                    ev_refs = [f"EV-{r['id']}:{r['evidence_type']}" for r in ev_rows]

                conn.execute(
                    """
                    UPDATE users
                    SET is_permanently_banned = 1,
                        ban_reason = ?,
                        is_suspended = 1,
                        suspension_reason = ?,
                        under_safety_restriction = 1,
                        hidden_from_discovery = 1,
                        vip_tier = 'free',
                        vip_expires_at = NULL,
                        vip_suspended = 1,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (reason, reason, now, target_user_id),
                )
                # Terminate all active matches & pending message requests
                conn.execute(
                    "UPDATE matches SET is_active = 0 WHERE user_a_id = ? OR user_b_id = ?",
                    (target_user_id, target_user_id),
                )
                conn.execute(
                    """
                    UPDATE message_requests
                    SET status = 'cancelled', responded_at = ?
                    WHERE (sender_id = ? OR recipient_id = ?) AND status = 'pending'
                    """,
                    (now, target_user_id, target_user_id),
                )
                ban_cur = conn.execute(
                    """
                    INSERT INTO bans (
                        user_id, admin_tg_id, report_id, reason, evidence_refs,
                        is_permanent, suppress_notification, created_at
                    ) VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (
                        target_user_id,
                        actor_tg_id,
                        report_id,
                        reason,
                        json.dumps(ev_refs),
                        1 if suppress_notification else 0,
                        now,
                    ),
                )
                ban_id = int(ban_cur.lastrowid)
                conn.execute(
                    """
                    INSERT INTO banned_identifiers (telegram_id, telegram_username, ban_id, created_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(telegram_id) DO UPDATE SET
                        telegram_username = COALESCE(excluded.telegram_username, banned_identifiers.telegram_username),
                        ban_id = excluded.ban_id
                    """,
                    (user["telegram_id"], user["telegram_username"], ban_id, now),
                )
                if report_id:
                    conn.execute(
                        "UPDATE reports SET status = 'substantiated', reviewed_at = ? WHERE id = ?",
                        (now, report_id),
                    )
            else:
                return False, f"Unknown safety action: {action}", None

            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action=f"safety_{action}",
                target_user_id=target_user_id,
                previous_status=prev_state,
                new_status=action,
                reason=reason,
            )

        return True, "Applied", self.get_user_by_id(target_user_id)

    def export_investigation_record(
        self, actor_tg_id: int, report_id: int
    ) -> Optional[Dict[str, Any]]:
        if not self.has_admin_capability(actor_tg_id, "safety"):
            return None
        detail = self.get_report_detail(report_id)
        if not detail:
            return None
        evidence = self.get_report_evidence_for_admin(actor_tg_id, report_id) or []
        access_logs = self.get_evidence_access_logs(report_id)
        relay_logs = self.get_relay_history_between(
            detail["reporter_id"], detail["reported_id"], limit=30
        )
        return {
            "report": detail,
            "evidence_items": evidence,
            "evidence_access_logs": access_logs,
            "related_relay_messages": relay_logs,
            "exported_at": utc_now_iso(),
            "exported_by_tg_id": actor_tg_id,
        }

    def purge_expired_evidence(self, actor_tg_id: Optional[int] = None) -> int:
        """
        Retention policy cleanup: purges expired evidence ONLY for closed/unsubstantiated reports.
        Active investigations ('pending', 'under_investigation') and permanent-ban cases are preserved.
        """
        now = utc_now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                """
                UPDATE report_evidence
                SET is_deleted = 1, file_id = NULL, text_content = '[PURGED_EXPIRED_EVIDENCE]', forwarded_meta = NULL
                WHERE is_deleted = 0
                  AND expires_at <= ?
                  AND report_id IN (
                      SELECT r.id FROM reports r
                      WHERE r.status IN ('closed', 'unsubstantiated')
                        AND r.id NOT IN (SELECT COALESCE(b.report_id, -1) FROM bans b)
                  )
                """,
                (now,),
            )
            purged = int(cur.rowcount)
            if purged > 0 or actor_tg_id is not None:
                self._write_audit_conn(
                    conn,
                    actor_tg_id=actor_tg_id,
                    actor_role=self.get_admin_role(actor_tg_id) if actor_tg_id else "system",
                    action="evidence_retention_purge",
                    new_status=f"purged_{purged}",
                    reason="Closed/unsubstantiated expired evidence cleanup",
                )
        return purged

    # ---------------- Ban Appeals (Section 25E) ----------------

    def submit_appeal(self, telegram_id: int, appeal_text: str) -> Tuple[bool, str, Optional[int]]:
        user = self.get_user_by_tg_id(telegram_id)
        if not user or not user.get("is_permanently_banned"):
            return False, "not_banned", None
        with self.connect() as conn:
            pending = conn.execute(
                "SELECT id FROM appeals WHERE user_id = ? AND status = 'pending'",
                (user["id"],),
            ).fetchone()
            if pending:
                return False, "already_pending", int(pending["id"])
            ban = conn.execute(
                "SELECT id FROM bans WHERE user_id = ? ORDER BY id DESC LIMIT 1",
                (user["id"],),
            ).fetchone()
            cur = conn.execute(
                """
                INSERT INTO appeals (user_id, ban_id, appeal_text, status, created_at)
                VALUES (?, ?, ?, 'pending', ?)
                """,
                (user["id"], ban["id"] if ban else None, appeal_text.strip()[:1500], utc_now_iso()),
            )
            appeal_id = int(cur.lastrowid)
            self._write_audit_conn(
                conn,
                actor_tg_id=telegram_id,
                actor_role="banned_user",
                action="ban_appeal_submitted",
                target_user_id=user["id"],
                new_status="pending",
                reason=f"Appeal #{appeal_id}",
            )
        return True, "submitted", appeal_id

    def get_pending_appeals(self, limit: int = 15) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT a.*, u.display_name, u.telegram_id, u.ban_reason
                FROM appeals a
                JOIN users u ON u.id = a.user_id
                WHERE a.status = 'pending'
                ORDER BY a.created_at ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def review_appeal(
        self, appeal_id: int, actor_tg_id: int, overturn: bool, note: str = ""
    ) -> Optional[Dict[str, Any]]:
        if not self.has_admin_capability(actor_tg_id, "permanent_ban"):
            return None
        role = self.get_admin_role(actor_tg_id)
        now = utc_now_iso()
        new_status = "overturned" if overturn else "upheld"
        with self.connect() as conn:
            ap = conn.execute("SELECT * FROM appeals WHERE id = ?", (appeal_id,)).fetchone()
            if not ap:
                return None
            conn.execute(
                """
                UPDATE appeals
                SET status = ?, reviewed_by_tg_id = ?, admin_note = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (new_status, actor_tg_id, note, now, appeal_id),
            )
            if overturn:
                conn.execute(
                    """
                    UPDATE users
                    SET is_permanently_banned = 0, ban_reason = NULL,
                        is_suspended = 0, suspension_reason = NULL,
                        under_safety_restriction = 0, restriction_reason = NULL,
                        hidden_from_discovery = 0, vip_suspended = 0, updated_at = ?
                    WHERE id = ?
                    """,
                    (now, ap["user_id"]),
                )
                u = conn.execute("SELECT telegram_id FROM users WHERE id = ?", (ap["user_id"],)).fetchone()
                if u:
                    conn.execute(
                        "DELETE FROM banned_identifiers WHERE telegram_id = ?",
                        (u["telegram_id"],),
                    )
            self._write_audit_conn(
                conn,
                actor_tg_id=actor_tg_id,
                actor_role=role,
                action=f"appeal_{new_status}",
                target_user_id=ap["user_id"],
                previous_status=ap["status"],
                new_status=new_status,
                reason=note,
            )
        return self.get_user_by_id(ap["user_id"])

    # ---------------- Legacy Report Alias & Stats ----------------

    def create_report(self, reporter_id: int, reported_id: int, reason: str) -> int:
        res = self.submit_safety_report(
            reporter_id=reporter_id,
            reported_id=reported_id,
            category="other_safety",
            reason=reason,
            block_reported=False,
        )
        return int(res["id"])

    def get_open_reports(self, limit: int = 10) -> List[Dict[str, Any]]:
        return self.get_safety_queue(status_filter="open_only", limit=limit)

    def resolve_report(
        self,
        report_id: int,
        status: str,
        admin_tg_id: int,
        note: str = "",
        suspend_reported: bool = False,
    ) -> Optional[Dict[str, Any]]:
        mapped = {
            "reviewed": "substantiated",
            "dismissed": "unsubstantiated",
        }.get(status, status)
        updated = self.update_investigation_status(
            report_id=report_id,
            actor_tg_id=admin_tg_id,
            status=mapped,
            note_append=note or None,
        )
        if updated and suspend_reported:
            self.apply_safety_enforcement(
                actor_tg_id=admin_tg_id,
                target_user_id=updated["reported_id"],
                action="suspend",
                reason=note or "Moderation action after user report",
                report_id=report_id,
            )
        return updated

    def set_user_suspension(
        self, user_id: int, suspended: bool, admin_tg_id: int, reason: str = ""
    ) -> Optional[Dict[str, Any]]:
        action = "suspend" if suspended else "clear_restrictions"
        _, _, user = self.apply_safety_enforcement(
            actor_tg_id=admin_tg_id,
            target_user_id=user_id,
            action=action,
            reason=reason,
        )
        return user

    def get_admin_stats(self) -> Dict[str, int]:
        now = datetime.now(timezone.utc)
        day_ago = (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        week_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")
        with self.connect() as conn:
            return {
                "total_users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "registered_users": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE registration_complete = 1"
                ).fetchone()[0],
                "verified_users": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE verification_status = 'approved'"
                ).fetchone()[0],
                "pending_verifications": conn.execute(
                    "SELECT COUNT(*) FROM verifications WHERE status = 'pending'"
                ).fetchone()[0],
                "active_24h": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE last_active_at >= ?", (day_ago,)
                ).fetchone()[0],
                "active_7d": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE last_active_at >= ?", (week_ago,)
                ).fetchone()[0],
                "dormant_users": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE is_dormant = 1"
                ).fetchone()[0],
                "suspended_users": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE is_suspended = 1"
                ).fetchone()[0],
                "banned_users": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE is_permanently_banned = 1"
                ).fetchone()[0],
                "vip_users": conn.execute(
                    "SELECT COUNT(*) FROM users WHERE vip_tier != 'free' AND vip_suspended = 0 AND vip_expires_at > ?",
                    (now_str,),
                ).fetchone()[0],
                "pending_payments": conn.execute(
                    "SELECT COUNT(*) FROM payments WHERE status = 'pending'"
                ).fetchone()[0],
                "pending_recommendations": conn.execute(
                    "SELECT COUNT(*) FROM match_recommendations WHERE admin_status = 'pending'"
                ).fetchone()[0],
                "total_matches": conn.execute(
                    "SELECT COUNT(*) FROM matches WHERE is_active = 1"
                ).fetchone()[0],
                "open_reports": conn.execute(
                    "SELECT COUNT(*) FROM reports WHERE status IN ('pending', 'under_investigation')"
                ).fetchone()[0],
                "urgent_reports": conn.execute(
                    "SELECT COUNT(*) FROM reports WHERE status IN ('pending', 'under_investigation') AND severity = 'urgent'"
                ).fetchone()[0],
                "pending_appeals": conn.execute(
                    "SELECT COUNT(*) FROM appeals WHERE status = 'pending'"
                ).fetchone()[0],
                "relay_messages": conn.execute(
                    "SELECT COUNT(*) FROM relay_messages"
                ).fetchone()[0],
            }

    # ---------------- AI Companion Memory ----------------

    def append_ai_message(self, user_id: int, role: str, content: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO ai_messages (user_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (user_id, role, content, utc_now_iso()),
            )

    def get_recent_ai_messages(self, user_id: int, limit: int = 20) -> List[Dict[str, str]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT role, content FROM ai_messages WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def clear_ai_history(self, user_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM ai_messages WHERE user_id = ?", (user_id,))
