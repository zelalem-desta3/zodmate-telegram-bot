"""Configuration management for Zodmate – AI Companion & Soulmate Finder."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _parse_int_list(raw: str) -> List[int]:
    ids: List[int] = []
    for part in raw.split(","):
        cleaned = part.strip()
        if cleaned.isdigit():
            ids.append(int(cleaned))
    return ids


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str = field(
        default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    )
    gemini_api_key: str = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip()
    )
    gemini_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-4-hydrogen").strip()
    )
    mini_app_url: str = field(
        default_factory=lambda: os.getenv("MINI_APP_URL", "").strip()
    )
    admin_telegram_ids: List[int] = field(
        default_factory=lambda: _parse_int_list(os.getenv("ADMIN_TELEGRAM_IDS", ""))
    )
    super_admin_telegram_ids: List[int] = field(
        default_factory=lambda: _parse_int_list(
            os.getenv("SUPER_ADMIN_TELEGRAM_IDS", os.getenv("ADMIN_TELEGRAM_IDS", ""))
        )
    )
    database_path: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_PATH",
            str(Path(__file__).resolve().parent / "data" / "zodmate.db"),
        ).strip()
    )
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").strip().upper()
    )
    log_file: str = field(
        default_factory=lambda: os.getenv(
            "LOG_FILE",
            str(Path(__file__).resolve().parent / "logs" / "zodmate_bot.log"),
        ).strip()
    )
    external_verification_webhook: str = field(
        default_factory=lambda: os.getenv("EXTERNAL_VERIFICATION_WEBHOOK", "").strip()
    )
    # Configurable payment integrations (never store raw card data)
    chapa_secret_key: str = field(
        default_factory=lambda: os.getenv("CHAPA_SECRET_KEY", "").strip()
    )
    stripe_secret_key: str = field(
        default_factory=lambda: os.getenv("STRIPE_SECRET_KEY", "").strip()
    )
    telebirr_app_id: str = field(
        default_factory=lambda: os.getenv("TELEBIRR_APP_ID", "").strip()
    )
    telebirr_merchant_id: str = field(
        default_factory=lambda: os.getenv("TELEBIRR_MERCHANT_ID", "").strip()
    )
    payment_callback_url: str = field(
        default_factory=lambda: os.getenv("PAYMENT_CALLBACK_URL", "").strip()
    )
    # Activity & retention policies
    inactive_hide_days: int = 30
    dormant_days: int = 90
    evidence_retention_days: int = int(os.getenv("EVIDENCE_RETENTION_DAYS", "90"))
    report_rate_limit_24h: int = 5
    video_min_seconds: int = 3
    video_max_seconds: int = 12
    ai_context_turns: int = 20

    def is_env_super_admin(self, telegram_id: int) -> bool:
        return telegram_id in self.super_admin_telegram_ids

    def is_env_admin(self, telegram_id: int) -> bool:
        return telegram_id in self.admin_telegram_ids or self.is_env_super_admin(
            telegram_id
        )


settings = Settings()
