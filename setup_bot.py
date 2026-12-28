#!/usr/bin/env python3
"""All-in-one interactive setup wizard for Zodmate Telegram Bot.

Configures .env secrets, verifies the Telegram Bot token via getMe,
registers public member commands + profile descriptions via Telegram Bot API
(keeping admin/safety commands hidden from regular members), initializes the
23-table SQLite database, and runs the unit test suite.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent
ENV_EXAMPLE_PATH = ROOT_DIR / ".env.example"
ENV_PATH = ROOT_DIR / ".env"

PUBLIC_BOT_COMMANDS: List[Dict[str, str]] = [
    {"command": "start", "description": "Register, verify profile, or open Zodmate"},
    {"command": "menu", "description": "Open the Zodmate main menu"},
    {"command": "zodmate", "description": "Chat with Zodmate AI Romantic Companion"},
    {"command": "discover", "description": "Browse and match with verified people"},
    {"command": "matches", "description": "View your mutual matches and chats"},
    {"command": "requests", "description": "View incoming message requests"},
    {"command": "vip", "description": "View VIP membership plans and priority perks"},
    {"command": "settings", "description": "Language, privacy, and account settings"},
]

BOT_DESCRIPTION = (
    "Zodmate – AI Romantic Companion & Real-Person Soulmate Finder.\n"
    "Supports English, አማርኛ, Español, العربية, 中文 & Français.\n"
    "18+ only · 5s video verification · Privacy-first dual-layer identity & safety."
)

BOT_SHORT_DESCRIPTION = (
    "Zodmate: AI Romantic Companion & Verified Real-Person Matching (18+)."
)


def mask_secret(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        return "(not set)"
    if len(cleaned) <= 8:
        return "****"
    return f"{cleaned[:4]}...{cleaned[-4:]}"


def parse_env_file(path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        values[key] = val
    return values


def _is_placeholder(key: str, value: str) -> bool:
    upper = value.strip().upper()
    if not upper:
        return True
    if key == "TELEGRAM_BOT_TOKEN" and "YOUR_TELEGRAM_BOT_TOKEN" in upper:
        return True
    if key == "GEMINI_API_KEY" and "YOUR_GEMINI_API_KEY" in upper:
        return True
    if key in ("SUPER_ADMIN_TELEGRAM_IDS", "ADMIN_TELEGRAM_IDS") and value.strip() == "123456789":
        return False
    return False


def write_env_file(path: Path, values: Dict[str, str]) -> None:
    ordered_keys = [
        ("TELEGRAM_BOT_TOKEN", "# Required Telegram Bot Token from @BotFather"),
        ("GEMINI_API_KEY", "\n# Required for Zodmate AI Companion & AI Matchmaking Advisory"),
        ("GEMINI_MODEL", ""),
        ("SUPER_ADMIN_TELEGRAM_IDS", "\n# Comma-separated numeric Telegram User IDs for Super Admins & Admins"),
        ("ADMIN_TELEGRAM_IDS", ""),
        ("CHAPA_SECRET_KEY", "\n# Optional Configurable Payment Integrations (raw card numbers are NEVER stored)"),
        ("STRIPE_SECRET_KEY", ""),
        ("TELEBIRR_APP_ID", ""),
        ("TELEBIRR_MERCHANT_ID", ""),
        ("PAYMENT_CALLBACK_URL", ""),
        ("EXTERNAL_VERIFICATION_WEBHOOK", "\n# Optional External Video Liveness Provider Webhook (leave blank unless integrated)"),
        ("DATABASE_PATH", "\n# Storage, Logging & Evidence Retention"),
        ("LOG_LEVEL", ""),
        ("LOG_FILE", ""),
        ("EVIDENCE_RETENTION_DAYS", ""),
    ]

    lines: List[str] = []
    seen = set()
    for key, header in ordered_keys:
        if header:
            lines.append(header)
        val = str(values.get(key, "")).replace('"', '\\"').strip()
        lines.append(f'{key}="{val}"')
        seen.add(key)

    for key, val in values.items():
        if key not in seen:
            safe_val = str(val).replace('"', '\\"').strip()
            lines.append(f'{key}="{safe_val}"')

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def telegram_api_call(token: str, method: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body)


def configure_telegram_bot_profile(token: str) -> Dict[str, Any]:
    me = telegram_api_call(token, "getMe")
    if not me.get("ok"):
        raise RuntimeError(me.get("description") or "Telegram getMe returned ok=false")

    telegram_api_call(token, "setMyCommands", {"commands": PUBLIC_BOT_COMMANDS})
    telegram_api_call(token, "setMyDescription", {"description": BOT_DESCRIPTION})
    telegram_api_call(token, "setMyShortDescription", {"short_description": BOT_SHORT_DESCRIPTION})
    return me.get("result") or {}


def _prompt_value(
    label: str,
    current: str,
    *,
    secret: bool = False,
    required: bool = False,
    allow_placeholder: bool = False,
) -> str:
    shown_default = mask_secret(current) if secret else (current or "(blank)")
    while True:
        prompt_text = f"{label} [{shown_default}]: "
        entered = (getpass.getpass(prompt_text) if secret else input(prompt_text)).strip()
        candidate = entered if entered else current.strip()
        if required and (not candidate or (not allow_placeholder and _is_placeholder("", candidate))):
            print("  -> Value is required. Please enter a valid value.")
            continue
        return candidate


def run_setup(non_interactive: bool = False, skip_telegram_api: bool = False, skip_tests: bool = False) -> int:
    print("=== Zodmate Telegram Bot – Full Setup ===\n")

    defaults = parse_env_file(ENV_EXAMPLE_PATH)
    existing = parse_env_file(ENV_PATH)
    merged: Dict[str, str] = {**defaults, **existing}

    for env_key in list(merged.keys()):
        if os.getenv(env_key):
            merged[env_key] = os.getenv(env_key, "").strip()

    if not non_interactive:
        print("Step 1/4: Configure API Keys & Super Admin IDs (press Enter to keep [default])\n")
        merged["TELEGRAM_BOT_TOKEN"] = _prompt_value(
            "Telegram Bot Token (@BotFather)",
            "" if _is_placeholder("TELEGRAM_BOT_TOKEN", merged.get("TELEGRAM_BOT_TOKEN", "")) else merged.get("TELEGRAM_BOT_TOKEN", ""),
            secret=True,
            required=True,
        )
        merged["GEMINI_API_KEY"] = _prompt_value(
            "Gemini API Key (Google AI Studio)",
            "" if _is_placeholder("GEMINI_API_KEY", merged.get("GEMINI_API_KEY", "")) else merged.get("GEMINI_API_KEY", ""),
            secret=True,
            required=False,
        )
        merged["SUPER_ADMIN_TELEGRAM_IDS"] = _prompt_value(
            "Super Admin Telegram ID(s) (comma-separated, from @userinfobot)",
            merged.get("SUPER_ADMIN_TELEGRAM_IDS", "123456789"),
            required=True,
        )
        merged["ADMIN_TELEGRAM_IDS"] = _prompt_value(
            "Admin Telegram ID(s) (comma-separated)",
            merged.get("ADMIN_TELEGRAM_IDS") or merged["SUPER_ADMIN_TELEGRAM_IDS"],
            required=False,
        )

        setup_payments = input("\nConfigure optional payment keys now (Chapa/Stripe/Telebirr)? [y/N]: ").strip().lower()
        if setup_payments in ("y", "yes"):
            merged["CHAPA_SECRET_KEY"] = _prompt_value("CHAPA_SECRET_KEY", merged.get("CHAPA_SECRET_KEY", ""), secret=True)
            merged["STRIPE_SECRET_KEY"] = _prompt_value("STRIPE_SECRET_KEY", merged.get("STRIPE_SECRET_KEY", ""), secret=True)
            merged["TELEBIRR_APP_ID"] = _prompt_value("TELEBIRR_APP_ID", merged.get("TELEBIRR_APP_ID", ""))
            merged["TELEBIRR_MERCHANT_ID"] = _prompt_value("TELEBIRR_MERCHANT_ID", merged.get("TELEBIRR_MERCHANT_ID", ""))

    write_env_file(ENV_PATH, merged)
    print(f"\n[OK] Saved configuration to {ENV_PATH.name}")

    # Step 2: Sync Telegram Bot profile & commands via Bot API
    token = merged.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not skip_telegram_api and token and not _is_placeholder("TELEGRAM_BOT_TOKEN", token):
        print("\nStep 2/4: Verifying Telegram Bot token & syncing public @BotFather commands...")
        try:
            bot_info = configure_telegram_bot_profile(token)
            username = bot_info.get("username", "unknown")
            first_name = bot_info.get("first_name", "Zodmate")
            print(f"[OK] Connected to @{username} ({first_name})")
            print(f"[OK] Synced {len(PUBLIC_BOT_COMMANDS)} member commands (admin/safety commands stay hidden).")
        except (urllib.error.URLError, RuntimeError, ValueError) as exc:
            print(f"[WARN] Could not sync with Telegram Bot API: {exc}")
            print("       You can re-run setup_bot.py anytime once connected or verify your token.")
    else:
        print("\nStep 2/4: Skipped live Telegram API sync.")

    # Step 3: Initialize SQLite database & log directory
    print("\nStep 3/4: Initializing SQLite database & directories...")
    sys.path.insert(0, str(ROOT_DIR))
    from database import Database

    db_rel = merged.get("DATABASE_PATH", "./data/zodmate.db").strip() or "./data/zodmate.db"
    db_path = Path(db_rel)
    if not db_path.is_absolute():
        db_path = ROOT_DIR / db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)

    log_rel = merged.get("LOG_FILE", "./logs/zodmate_bot.log").strip() or "./logs/zodmate_bot.log"
    log_path = Path(log_rel)
    if not log_path.is_absolute():
        log_path = ROOT_DIR / log_path
    log_path.parent.mkdir(parents=True, exist_ok=True)

    db = Database(str(db_path))
    db.init_db()
    print(f"[OK] SQLite schema initialized at {db_path}")

    # Step 4: Run verification tests
    if not skip_tests:
        print("\nStep 4/4: Running unit tests...")
        suite = unittest.defaultTestLoader.discover(str(ROOT_DIR / "tests"))
        runner = unittest.TextTestRunner(verbosity=1)
        result = runner.run(suite)
        if not result.wasSuccessful():
            print("\n[FAIL] Some unit tests failed. Review output above.")
            return 1
        print("[OK] All unit tests passed.")
    else:
        print("\nStep 4/4: Skipped unit tests.")

    print("\nSetup complete! Launch the bot with:")
    print("  python3 bot.py   (or ./start_linux.sh / start_windows.bat)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Setup Zodmate Telegram Bot")
    parser.add_argument("--non-interactive", action="store_true", help="Write/validate .env without prompts")
    parser.add_argument("--skip-telegram-api", action="store_true", help="Skip live Telegram Bot API calls")
    parser.add_argument("--skip-tests", action="store_true", help="Skip running unittest suite")
    args = parser.parse_args()
    return run_setup(
        non_interactive=args.non_interactive,
        skip_telegram_api=args.skip_telegram_api,
        skip_tests=args.skip_tests,
    )


if __name__ == "__main__":
    raise SystemExit(main())
