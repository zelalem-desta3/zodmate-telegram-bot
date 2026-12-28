"""AI-Assisted Administrator Matchmaking & Safety Triage (Advisory Only) for Zodmate."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from config import settings
from database import Database, _gender_matches_interest

logger = logging.getLogger("zodmate.ai_admin")


def _gemini_model_candidates() -> List[str]:
    ordered: List[str] = []
    for candidate in (
        settings.gemini_model,
        "gemini-4-hydrogen",
        "gemini-3.8-flash",
        "gemini-3.1-flash-lite",
    ):
        if candidate and candidate not in ordered:
            ordered.append(candidate)
    return ordered


def _deterministic_pair_score(
    ua: Dict[str, Any], ub: Dict[str, Any], mutual_like: bool
) -> Dict[str, Any]:
    score = 45
    reasons: List[str] = []
    incompatibilities: List[str] = []

    purposes_a = set(ua.get("purposes") or [])
    purposes_b = set(ub.get("purposes") or [])
    shared_purposes = sorted(purposes_a.intersection(purposes_b))
    if shared_purposes:
        score += min(25, len(shared_purposes) * 12)
        purpose_compat = f"Aligned on: {', '.join(shared_purposes)}"
    else:
        purpose_compat = "No overlapping relationship purpose"
        incompatibilities.append("Different relationship purposes")

    interests_a = {i.strip().lower(): i.strip() for i in (ua.get("interests") or [])}
    interests_b = {i.strip().lower(): i.strip() for i in (ub.get("interests") or [])}
    shared_int_keys = set(interests_a.keys()).intersection(interests_b.keys())
    shared_interests = [interests_a[k] for k in sorted(shared_int_keys)]
    if shared_interests:
        score += min(15, len(shared_interests) * 5)

    if (ua.get("city") or "").strip().lower() == (ub.get("city") or "").strip().lower():
        score += 8
        reasons.append("Same city")
    else:
        incompatibilities.append(f"Different cities ({ua.get('city')} vs {ub.get('city')})")

    if mutual_like:
        score += 12
        reasons.append("Mutual like recorded")

    if ua.get("is_vip_active") or ub.get("is_vip_active"):
        score = min(99, score + 4)
        reasons.append("VIP priority ranking factor applied")

    score = max(10, min(98, score))
    explanation = (
        f"Estimated compatibility (~{score}% heuristic estimate, not a guarantee). "
        + ("; ".join(reasons) if reasons else "Reciprocal age and gender preferences match.")
    )
    suggested_intro = (
        f"Hi {ub.get('display_name')}, Zodmate noticed you and {ua.get('display_name')} share compatible "
        "relationship goals and interests. Would you like to connect privately?"
    )
    return {
        "estimated_score": score,
        "explanation": explanation,
        "shared_interests": shared_interests,
        "purpose_compatibility": purpose_compat,
        "incompatibilities": "; ".join(incompatibilities) if incompatibilities else "None detected",
        "suggested_intro": suggested_intro,
    }


def generate_ai_match_recommendations(
    db: Database, max_pairs: int = 5
) -> List[Dict[str, Any]]:
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM users
            WHERE registration_complete = 1
              AND verification_status = 'approved'
              AND is_suspended = 0
              AND is_permanently_banned = 0
              AND under_safety_restriction = 0
              AND is_dormant = 0
              AND hidden_from_discovery = 0
              AND user_hidden_profile = 0
            ORDER BY last_active_at DESC
            LIMIT 40
            """
        ).fetchall()
        mutual_rows = conn.execute(
            """
            SELECT s1.swiper_id AS a, s1.target_id AS b
            FROM swipes s1
            JOIN swipes s2 ON s1.swiper_id = s2.target_id AND s1.target_id = s2.swiper_id
            WHERE s1.action = 'like' AND s2.action = 'like'
            """
        ).fetchall()
        mutual_set = {(min(r["a"], r["b"]), max(r["a"], r["b"])) for r in mutual_rows}

    users = [db._row_to_user(r) for r in rows if r is not None]
    candidates: List[Dict[str, Any]] = []

    for i in range(len(users)):
        for j in range(i + 1, len(users)):
            ua = users[i]
            ub = users[j]
            assert ua is not None and ub is not None
            if db.is_blocked_either_way(ua["id"], ub["id"]):
                continue
            if not (ua["min_pref_age"] <= (ub["age"] or 18) <= ua["max_pref_age"]):
                continue
            if not (ub["min_pref_age"] <= (ua["age"] or 18) <= ub["max_pref_age"]):
                continue
            if not _gender_matches_interest(ub["gender"] or "", ua["interested_in"] or "everyone"):
                continue
            if not _gender_matches_interest(ua["gender"] or "", ub["interested_in"] or "everyone"):
                continue

            is_mutual = (min(ua["id"], ub["id"]), max(ua["id"], ub["id"])) in mutual_set
            analysis = _deterministic_pair_score(ua, ub, is_mutual)
            candidates.append(
                {
                    "user_a": ua,
                    "user_b": ub,
                    "mutual_like": is_mutual,
                    **analysis,
                }
            )

    candidates.sort(key=lambda c: c["estimated_score"], reverse=True)
    top = candidates[:max_pairs]

    if settings.gemini_api_key and top:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.gemini_api_key)
            summary_payload = [
                {
                    "pair_index": idx,
                    "a_age": item["user_a"]["age"],
                    "a_city": item["user_a"]["city"],
                    "a_purposes": item["user_a"]["purposes"],
                    "a_bio": item["user_a"]["bio"],
                    "b_age": item["user_b"]["age"],
                    "b_city": item["user_b"]["city"],
                    "b_purposes": item["user_b"]["purposes"],
                    "b_bio": item["user_b"]["bio"],
                    "mutual_like": item["mutual_like"],
                }
                for idx, item in enumerate(top)
            ]
            prompt = (
                "You are an AI matchmaking advisor assisting a Zodmate Administrator. "
                "For each pair, return JSON array of objects with keys: "
                "pair_index (int), estimated_score (int 1-99), explanation (string noting it is an estimate), "
                "incompatibilities (string), suggested_intro (warm 1-sentence intro without exposing Telegram IDs).\n\n"
                + json.dumps(summary_payload)
            )
            resp: Any = None
            for model_name in _gemini_model_candidates():
                if not model_name:
                    continue
                try:
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(response_mime_type="application/json"),
                    )
                    break
                except Exception as inner_exc:
                    if "404" in str(inner_exc).lower() or "not_found" in str(inner_exc).lower():
                        continue
                    raise
            parsed = json.loads(((resp.text if resp else "") or "[]").strip())
            if isinstance(parsed, list):
                for entry in parsed:
                    idx = entry.get("pair_index")
                    if isinstance(idx, int) and 0 <= idx < len(top):
                        top[idx]["estimated_score"] = int(
                            entry.get("estimated_score", top[idx]["estimated_score"])
                        )
                        top[idx]["explanation"] = str(
                            entry.get("explanation", top[idx]["explanation"])
                        )
                        top[idx]["incompatibilities"] = str(
                            entry.get("incompatibilities", top[idx]["incompatibilities"])
                        )
                        top[idx]["suggested_intro"] = str(
                            entry.get("suggested_intro", top[idx]["suggested_intro"])
                        )
        except Exception as exc:
            logger.warning("Gemini AI matchmaking enrichment skipped (%s).", exc)

    created_recs: List[Dict[str, Any]] = []
    for item in top:
        rec_id = db.create_match_recommendation(
            user_a_id=item["user_a"]["id"],
            user_b_id=item["user_b"]["id"],
            source="ai",
            estimated_score=item["estimated_score"],
            explanation=item["explanation"],
            shared_interests=item["shared_interests"],
            purpose_compatibility=item["purpose_compatibility"],
            incompatibilities=item["incompatibilities"],
            mutual_like=item["mutual_like"],
            suggested_intro=item["suggested_intro"],
        )
        rec = db.get_recommendation(rec_id)
        if rec:
            created_recs.append(rec)
    return created_recs


def analyze_safety_flags(db: Database) -> List[Dict[str, Any]]:
    """Advisory safety triage surfacing urgent reports, repeated blocks, or suspicious reporting patterns."""
    flags: List[Dict[str, Any]] = []
    with db.connect() as conn:
        reported = conn.execute(
            """
            SELECT u.id, u.display_name, r.severity, COUNT(r.id) AS report_count
            FROM reports r
            JOIN users u ON u.id = r.reported_id
            WHERE r.status IN ('pending', 'under_investigation')
              AND u.is_permanently_banned = 0
            GROUP BY u.id
            ORDER BY CASE MAX(r.severity) WHEN 'urgent' THEN 3 WHEN 'high' THEN 2 ELSE 1 END DESC, report_count DESC
            LIMIT 10
            """
        ).fetchall()
        for r in reported:
            flags.append(
                {
                    "user_id": r["id"],
                    "display_name": r["display_name"],
                    "severity": r["severity"],
                    "reason": f"{r['report_count']} active safety report(s) (evaluate evidence before acting)",
                    "suggested_action": "Open Safety & Reports Dashboard to inspect evidence",
                }
            )

        abusive_reporters = conn.execute(
            """
            SELECT ra.reporter_id, u.display_name, COUNT(ra.id) AS flag_count
            FROM reporter_abuse_logs ra
            JOIN users u ON u.id = ra.reporter_id
            GROUP BY ra.reporter_id
            LIMIT 5
            """
        ).fetchall()
        for ar in abusive_reporters:
            flags.append(
                {
                    "user_id": ar["reporter_id"],
                    "display_name": ar["display_name"],
                    "severity": "medium",
                    "reason": f"Suspicious reporting pattern ({ar['flag_count']} flag(s))",
                    "suggested_action": "Review reporter history for potential false-report abuse",
                }
            )
    return flags
