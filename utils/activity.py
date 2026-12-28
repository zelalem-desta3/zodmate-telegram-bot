"""Bot-interaction activity status helpers for Zodmate."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from database import parse_utc
from i18n import t


def compute_activity_key(
    last_active_at: Optional[str],
    now: Optional[datetime] = None,
) -> str:
    dt = parse_utc(last_active_at)
    if dt is None:
        return "activity_inactive"
    ref = now or datetime.now(timezone.utc)
    delta = ref - dt
    if delta <= timedelta(hours=1):
        return "activity_recent"
    if delta <= timedelta(hours=24):
        return "activity_today"
    if delta <= timedelta(days=7):
        return "activity_week"
    return "activity_inactive"


def format_activity_status(lang: str, last_active_at: Optional[str]) -> str:
    return t(lang, compute_activity_key(last_active_at))
