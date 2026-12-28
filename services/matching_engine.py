"""Intelligent Compatibility & Discovery Matching Engine for Zodmate.

This module implements a modular, explainable, multi-dimensional compatibility
engine that ranks and explains candidate matches on top of the existing
(already-filtered) discovery candidate pool. It is deliberately independent of
``database.py`` and Telegram so it can be unit tested in isolation.

Design notes
------------
* Hard eligibility (age range, blocks, bans, verification, safety holds,
  gender preference) is enforced upstream by the existing SQL in
  ``Database.get_next_discovery_candidate`` / ``search_manual_candidates``.
  This engine never overrides those checks; it only scores and explains
  candidates that have already cleared them.
* The current onboarding flow (``handlers/onboarding.py``) only collects:
  age, gender, interested_in, city, bio, purposes, free-form interests/hobbies,
  min/max preferred age, and an optional ``communication_pref`` field that is
  stored but not yet asked for during onboarding. There is no dedicated
  "values", "personality trait", or "lifestyle" questionnaire in the data
  model today. Rather than inventing data we don't have, dimensions that
  depend on fields the app doesn't collect yet are intentionally left out of
  the default weighting (see ``Weights`` and the module docstring in
  ``DIMENSION_NOTES``) and are flagged as future-work in the audit report.
  Missing information is NEVER treated as a negative signal: a dimension with
  no underlying data is simply excluded from that pair's score and the
  remaining weights are renormalized.
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

ENGINE_VERSION = "1.0.0"

# --------------------------------------------------------------------------
# Interest taxonomy (static, offline, no external embedding API required).
# Maps a normalized interest term to one or more categories, and provides a
# small synonym table so free-typed interests ("hiking", "mountain trekking")
# are recognized as related without needing an exact string match.
# --------------------------------------------------------------------------

INTEREST_CATEGORIES: Dict[str, str] = {
    # Technology
    "programming": "technology",
    "coding": "technology",
    "software": "technology",
    "ai": "technology",
    "artificial intelligence": "technology",
    "machine learning": "technology",
    "cybersecurity": "technology",
    "ethical hacking": "technology",
    "gaming": "technology",
    "video games": "technology",
    "tech": "technology",
    # Outdoor
    "hiking": "outdoor",
    "mountain trekking": "outdoor",
    "trekking": "outdoor",
    "camping": "outdoor",
    "travel": "outdoor",
    "traveling": "outdoor",
    "nature": "outdoor",
    "sports": "outdoor",
    "football": "outdoor",
    "running": "outdoor",
    "cycling": "outdoor",
    # Arts
    "photography": "arts",
    "music": "arts",
    "drawing": "arts",
    "painting": "arts",
    "art": "arts",
    "dancing": "arts",
    "movies": "arts",
    "film": "arts",
    # Food & social
    "coffee": "social",
    "food": "social",
    "cooking": "social",
    "wine": "social",
    "restaurants": "social",
    "nightlife": "social",
    # Learning / mind
    "reading": "learning",
    "books": "learning",
    "literature": "learning",
    "writing": "learning",
    "languages": "learning",
    "fitness": "wellness",
    "yoga": "wellness",
    "gym": "wellness",
    "meditation": "wellness",
}

# Interests that commonly pair well even without exact or category overlap
# (used for "complementary interests" rather than pretending they're similar).
COMPLEMENTARY_CATEGORY_PAIRS = {
    frozenset({"arts", "outdoor"}),      # e.g. photography <-> traveling
    frozenset({"technology", "arts"}),   # e.g. photography <-> programming
    frozenset({"wellness", "outdoor"}),
    frozenset({"social", "arts"}),
}


def _normalize_interest(raw: str) -> str:
    return re.sub(r"\s+", " ", raw.strip().lower())


def _categorize(interest: str) -> Optional[str]:
    norm = _normalize_interest(interest)
    if norm in INTEREST_CATEGORIES:
        return INTEREST_CATEGORIES[norm]
    # loose containment match for multi-word free text, e.g. "love hiking trips"
    for key, cat in INTEREST_CATEGORIES.items():
        if key in norm or norm in key:
            return cat
    return None


# --------------------------------------------------------------------------
# Relationship purpose compatibility matrix.
# Scores are 0-100: 100 = fully aligned, ~50 = partially compatible
# (e.g. friendship-adjacent purposes), low = meaningfully incompatible.
# The matrix is symmetric; unseen combinations fall back to a neutral 40.
# --------------------------------------------------------------------------

_P_SERIOUS = "serious_relationship"
_P_BLIND = "blind_date"
_P_SEX = "sex_only"
_P_TALK = "online_talking_friend"
_P_FRIEND = "friend_zone"
_P_LIKE = "like_like"

PURPOSE_COMPAT_MATRIX: Dict[frozenset, int] = {
    frozenset({_P_SERIOUS}): 100,
    frozenset({_P_SERIOUS, _P_BLIND}): 85,
    frozenset({_P_SERIOUS, _P_LIKE}): 80,
    frozenset({_P_SERIOUS, _P_TALK}): 55,
    frozenset({_P_SERIOUS, _P_FRIEND}): 30,
    frozenset({_P_SERIOUS, _P_SEX}): 10,
    frozenset({_P_BLIND}): 100,
    frozenset({_P_BLIND, _P_LIKE}): 85,
    frozenset({_P_BLIND, _P_TALK}): 60,
    frozenset({_P_BLIND, _P_FRIEND}): 40,
    frozenset({_P_BLIND, _P_SEX}): 35,
    frozenset({_P_SEX}): 100,
    frozenset({_P_SEX, _P_LIKE}): 40,
    frozenset({_P_SEX, _P_TALK}): 25,
    frozenset({_P_SEX, _P_FRIEND}): 20,
    frozenset({_P_TALK}): 100,
    frozenset({_P_TALK, _P_FRIEND}): 85,
    frozenset({_P_TALK, _P_LIKE}): 55,
    frozenset({_P_FRIEND}): 100,
    frozenset({_P_FRIEND, _P_LIKE}): 45,
    frozenset({_P_LIKE}): 100,
}


def _purpose_pair_score(a: str, b: str) -> int:
    key = frozenset({a, b})
    if key in PURPOSE_COMPAT_MATRIX:
        return PURPOSE_COMPAT_MATRIX[key]
    return 40


def purpose_compatibility(purposes_a: List[str], purposes_b: List[str]) -> Tuple[Optional[float], List[str]]:
    """Returns (score 0-100 or None if either side has no stated purpose, best shared purposes)."""
    if not purposes_a or not purposes_b:
        return None, []
    best_pairs: List[Tuple[int, str, str]] = []
    for pa in purposes_a:
        for pb in purposes_b:
            best_pairs.append((_purpose_pair_score(pa, pb), pa, pb))
    if not best_pairs:
        return None, []
    best_pairs.sort(key=lambda x: x[0], reverse=True)
    top_score = best_pairs[0][0]
    # Average of the top 2 best alignments (if available) to reward multiple
    # overlapping purposes without just taking a single lucky pairing.
    top_n = best_pairs[:2]
    avg_score = sum(p[0] for p in top_n) / len(top_n)
    shared = sorted({pa for pa in purposes_a if pa in purposes_b})
    return avg_score if shared else top_score, shared


def interest_compatibility(
    interests_a: List[str], interests_b: List[str]
) -> Tuple[Optional[float], List[str], List[str]]:
    """Returns (score 0-100 or None, shared_interests, complementary_interests)."""
    norm_a = {_normalize_interest(i): i for i in interests_a if str(i).strip()}
    norm_b = {_normalize_interest(i): i for i in interests_b if str(i).strip()}
    if not norm_a or not norm_b:
        return None, [], []

    exact = sorted(set(norm_a) & set(norm_b))
    shared_display = [norm_a[k] for k in exact]

    cats_a = {k: _categorize(k) for k in norm_a}
    cats_b = {k: _categorize(k) for k in norm_b}

    # Semantic / hierarchical: same category, different exact term.
    semantic_pairs: List[Tuple[str, str]] = []
    for ka, ca in cats_a.items():
        if ca is None or ka in exact:
            continue
        for kb, cb in cats_b.items():
            if cb == ca and kb not in exact:
                semantic_pairs.append((norm_a[ka], norm_b[kb]))

    # Complementary: different but historically pairing-well categories.
    complementary: List[str] = []
    cat_set_a = {c for c in cats_a.values() if c}
    cat_set_b = {c for c in cats_b.values() if c}
    for ca in cat_set_a:
        for cb in cat_set_b:
            if ca != cb and frozenset({ca, cb}) in COMPLEMENTARY_CATEGORY_PAIRS:
                complementary.append(f"{ca} ↔ {cb}")

    total_a = len(norm_a)
    total_b = len(norm_b)
    exact_ratio = len(exact) / max(1, min(total_a, total_b))
    semantic_ratio = len(semantic_pairs) / max(1, min(total_a, total_b))

    score = 100.0 * min(1.0, exact_ratio) * 0.7 + 100.0 * min(1.0, semantic_ratio) * 0.3
    if not exact and not semantic_pairs and complementary:
        # No overlapping taste, but genuinely complementary -> modest score,
        # never zero, never pretending it's a strong taste match.
        score = 35.0
    score = max(0.0, min(100.0, score))
    return score, shared_display, sorted(set(complementary))


def age_compatibility(
    age_a: Optional[int],
    age_b: Optional[int],
    min_pref_a: Optional[int],
    max_pref_a: Optional[int],
    min_pref_b: Optional[int],
    max_pref_b: Optional[int],
) -> Tuple[Optional[float], bool, bool]:
    """Fine-grained ranking score for an already-eligible pair.

    Hard eligibility (does A's range include B's age and vice versa) is
    enforced upstream in SQL; this only produces a smooth 0-100 preference
    for ordering within the eligible set, plus the two directional booleans
    so callers/tests can see whether each side's own range accepted the
    other (used for explanations, not as a new hard filter).
    """
    if age_a is None or age_b is None:
        return None, True, True
    a_accepts_b = min_pref_a is None or max_pref_a is None or (min_pref_a <= age_b <= max_pref_a)
    b_accepts_a = min_pref_b is None or max_pref_b is None or (min_pref_b <= age_a <= max_pref_b)
    distance = abs(age_a - age_b)
    # Smooth falloff: identical age = 100, ~15 years apart approaches 40.
    score = max(40.0, 100.0 - distance * 4.0)
    return score, a_accepts_b, b_accepts_a


def geographic_compatibility(city_a: Optional[str], city_b: Optional[str]) -> Optional[float]:
    if not city_a or not city_b:
        return None
    ca, cb = city_a.strip().lower(), city_b.strip().lower()
    if not ca or not cb:
        return None
    return 100.0 if ca == cb else 45.0


def lifestyle_compatibility(pref_a: Optional[str], pref_b: Optional[str]) -> Optional[float]:
    """Uses the optional ``communication_pref`` free-text field when both
    sides have voluntarily provided one. Returns None (excluded, not
    penalized) when either side hasn't supplied it, since the current
    onboarding flow does not yet ask this question of every user."""
    if not pref_a or not pref_b:
        return None
    a, b = pref_a.strip().lower(), pref_b.strip().lower()
    if not a or not b:
        return None
    return 100.0 if a == b else 55.0


def profile_completeness(user: Dict[str, Any]) -> float:
    fields = [
        user.get("bio"),
        user.get("photo_file_id"),
        user.get("interests"),
        user.get("purposes"),
        user.get("communication_pref"),
    ]
    present = sum(1 for f in fields if f)
    return 100.0 * present / len(fields)


@dataclass
class Weights:
    purpose: float = 0.30
    interests: float = 0.30
    age: float = 0.18
    geographic: float = 0.12
    lifestyle: float = 0.07
    completeness: float = 0.03

    def as_dict(self) -> Dict[str, float]:
        return {
            "purpose": self.purpose,
            "interests": self.interests,
            "age": self.age,
            "geographic": self.geographic,
            "lifestyle": self.lifestyle,
            "completeness": self.completeness,
        }


DEFAULT_WEIGHTS = Weights()

# Honest accounting of what the master spec asked for vs. what today's data
# model actually supports. Surfaced in the audit report, not invented here.
DIMENSION_NOTES = {
    "values_and_expectations": (
        "No dedicated onboarding field exists yet (no values/expectations "
        "questionnaire). Currently folded into purpose + interests. "
        "Recommended future work: add an optional values questionnaire."
    ),
    "personality": (
        "No personality fields are collected during onboarding. Not "
        "scored; recommended future work: optional, voluntary personality "
        "tags (e.g. introvert/extrovert, social pace)."
    ),
    "communication_compatibility": (
        "Partially supported via the existing but currently-unused "
        "`communication_pref` column. Scored only when BOTH users have "
        "set it; otherwise excluded (not penalized)."
    ),
}


def _weighted_average(parts: List[Tuple[Optional[float], float]]) -> Tuple[float, float]:
    """Combine (score, weight) pairs, dropping Nones and renormalizing.

    Returns (score, confidence) where confidence is the fraction of the
    total configured weight that was actually backed by real data.
    """
    total_weight = sum(w for _, w in parts)
    available_weight = sum(w for s, w in parts if s is not None)
    if available_weight <= 0:
        return 0.0, 0.0
    score = sum(s * w for s, w in parts if s is not None) / available_weight
    confidence = available_weight / total_weight if total_weight else 0.0
    return score, confidence


def _directional_score(
    viewer: Dict[str, Any], candidate: Dict[str, Any], weights: Weights
) -> Tuple[float, float, Dict[str, Optional[float]]]:
    purpose_score, shared_purposes = purpose_compatibility(
        viewer.get("purposes") or [], candidate.get("purposes") or []
    )
    interest_score, shared_interests, complementary = interest_compatibility(
        viewer.get("interests") or [], candidate.get("interests") or []
    )
    age_score, _, _ = age_compatibility(
        viewer.get("age"),
        candidate.get("age"),
        viewer.get("min_pref_age"),
        viewer.get("max_pref_age"),
        candidate.get("min_pref_age"),
        candidate.get("max_pref_age"),
    )
    geo_score = geographic_compatibility(viewer.get("city"), candidate.get("city"))
    lifestyle_score = lifestyle_compatibility(
        viewer.get("communication_pref"), candidate.get("communication_pref")
    )
    completeness_score = profile_completeness(candidate)

    parts = [
        (purpose_score, weights.purpose),
        (interest_score, weights.interests),
        (age_score, weights.age),
        (geo_score, weights.geographic),
        (lifestyle_score, weights.lifestyle),
        (completeness_score, weights.completeness),
    ]
    score, confidence = _weighted_average(parts)
    dims = {
        "purpose_compatibility": purpose_score,
        "interest_compatibility": interest_score,
        "age_compatibility": age_score,
        "geographic_compatibility": geo_score,
        "lifestyle_compatibility": lifestyle_score,
        "completeness": completeness_score,
    }
    return score, confidence, dims


@dataclass
class CompatibilityResult:
    compatibility_score: int
    confidence: float
    purpose_compatibility: Optional[float]
    interest_compatibility: Optional[float]
    age_compatibility: Optional[float]
    geographic_compatibility: Optional[float]
    lifestyle_compatibility: Optional[float]
    shared_interests: List[str] = field(default_factory=list)
    complementary_interests: List[str] = field(default_factory=list)
    shared_purposes: List[str] = field(default_factory=list)
    positive_factors: List[str] = field(default_factory=list)
    potential_differences: List[str] = field(default_factory=list)
    recommendation_reason: str = ""
    engine_version: str = ENGINE_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            "compatibility_score": self.compatibility_score,
            "confidence": round(self.confidence, 2),
            "purpose_compatibility": self.purpose_compatibility,
            "interest_compatibility": self.interest_compatibility,
            "age_compatibility": self.age_compatibility,
            "geographic_compatibility": self.geographic_compatibility,
            "lifestyle_compatibility": self.lifestyle_compatibility,
            "shared_interests": self.shared_interests,
            "complementary_interests": self.complementary_interests,
            "positive_factors": self.positive_factors,
            "potential_differences": self.potential_differences,
            "recommendation_reason": self.recommendation_reason,
            "engine_version": self.engine_version,
        }


def compute_compatibility(
    viewer: Dict[str, Any],
    candidate: Dict[str, Any],
    weights: Optional[Weights] = None,
) -> CompatibilityResult:
    """Reciprocal, explainable compatibility between viewer and candidate.

    Combines the two directional scores (viewer's view of candidate, and
    candidate's view of viewer) with a weighted geometric mean so a strong
    one-sided attraction can never masquerade as a strong mutual match.
    """
    w = weights or DEFAULT_WEIGHTS
    score_v, conf_v, dims_v = _directional_score(viewer, candidate, w)
    score_c, conf_c, dims_c = _directional_score(candidate, viewer, w)

    # Floor at 1.0 so a single zero dimension doesn't fully collapse the
    # geometric mean to literal zero (it should still rank very low).
    floored_v = max(1.0, score_v)
    floored_c = max(1.0, score_c)
    reciprocal_score = math.sqrt(floored_v * floored_c)
    confidence = (conf_v + conf_c) / 2.0

    _, shared_purposes = purpose_compatibility(
        viewer.get("purposes") or [], candidate.get("purposes") or []
    )
    _, shared_interests, complementary = interest_compatibility(
        viewer.get("interests") or [], candidate.get("interests") or []
    )

    positive: List[str] = []
    negative: List[str] = []

    if dims_v["purpose_compatibility"] is not None:
        if dims_v["purpose_compatibility"] >= 75:
            positive.append("Both are aligned on relationship purpose")
        elif dims_v["purpose_compatibility"] <= 30:
            negative.append("Relationship purposes may not align")
    if shared_interests:
        positive.append(f"Shares interests: {', '.join(shared_interests[:4])}")
    elif complementary:
        positive.append("Has complementary (not identical) interests")
    if dims_v["age_compatibility"] is not None and dims_v["age_compatibility"] >= 85:
        positive.append("Ages are close and mutually within preferred range")
    if dims_v["geographic_compatibility"] == 100.0:
        positive.append("Same city")
    elif dims_v["geographic_compatibility"] == 45.0:
        negative.append("Different cities")

    if score_v < 40 or score_c < 40:
        negative.append("Compatibility is notably one-sided")

    if reciprocal_score >= 75:
        reason = "Strong mutual compatibility across purpose and interests."
    elif reciprocal_score >= 55:
        reason = "Reasonable overall compatibility with some differences."
    else:
        reason = "Limited compatibility based on current profile information."

    return CompatibilityResult(
        compatibility_score=int(round(reciprocal_score)),
        confidence=confidence,
        purpose_compatibility=dims_v["purpose_compatibility"],
        interest_compatibility=dims_v["interest_compatibility"],
        age_compatibility=dims_v["age_compatibility"],
        geographic_compatibility=dims_v["geographic_compatibility"],
        lifestyle_compatibility=dims_v["lifestyle_compatibility"],
        shared_interests=shared_interests,
        complementary_interests=complementary,
        shared_purposes=shared_purposes,
        positive_factors=positive,
        potential_differences=negative,
        recommendation_reason=reason,
    )


# --------------------------------------------------------------------------
# Discovery diversity: bucket an already hard-eligible candidate pool into
# core / complementary / exploration groups and sample according to a
# configurable ratio. VIP priority is applied as a separate, final
# tie-break boost on top of compatibility (never baked into the score
# itself), per the "VIP must never manufacture compatibility" requirement.
# --------------------------------------------------------------------------


@dataclass
class DiversityConfig:
    core_ratio: float = 0.70
    complementary_ratio: float = 0.20
    exploration_ratio: float = 0.10
    core_threshold: float = 65.0
    complementary_threshold: float = 35.0


def rank_candidates(
    viewer: Dict[str, Any],
    candidates: List[Dict[str, Any]],
    weights: Optional[Weights] = None,
    diversity: Optional[DiversityConfig] = None,
    vip_boost: float = 100.0,
    vip_boost_enabled: bool = True,
    rng: Optional[random.Random] = None,
) -> List[Tuple[Dict[str, Any], CompatibilityResult, float]]:
    """Score, bucket, and order an eligible candidate pool.

    Returns a list of (candidate, CompatibilityResult, final_rank_score)
    tuples, highest-ranked first. ``candidates`` must already have passed
    all hard eligibility/safety checks — this function only ranks.
    """
    w = weights or DEFAULT_WEIGHTS
    d = diversity or DiversityConfig()
    r = rng or random

    scored: List[Tuple[Dict[str, Any], CompatibilityResult]] = [
        (c, compute_compatibility(viewer, c, w)) for c in candidates
    ]

    core = [t for t in scored if t[1].compatibility_score >= d.core_threshold]
    complementary = [
        t
        for t in scored
        if d.complementary_threshold <= t[1].compatibility_score < d.core_threshold
    ]
    exploration = [t for t in scored if t[1].compatibility_score < d.complementary_threshold]

    for bucket in (core, complementary, exploration):
        bucket.sort(key=lambda t: t[1].compatibility_score, reverse=True)

    def _vip_rank_score(candidate: Dict[str, Any], base: float) -> float:
        boost = vip_boost if (vip_boost_enabled and candidate.get("is_vip_active")) else 0.0
        jitter = r.uniform(0.0, 6.0)
        return base + boost + jitter

    # Rank *within* each bucket by quality (VIP boost + jitter as a
    # tie-break), but the FINAL order across buckets is governed by the
    # diversity ratios via a proportional (smooth weighted round-robin)
    # interleave -- never by re-sorting the whole pool by raw score, which
    # would silently erase the diversity policy entirely.
    bucket_queues: List[List[Tuple[Dict[str, Any], CompatibilityResult, float]]] = []
    for bucket in (core, complementary, exploration):
        with_rank = [
            (c, result, _vip_rank_score(c, float(result.compatibility_score)))
            for c, result in bucket
        ]
        with_rank.sort(key=lambda t: t[2], reverse=True)
        bucket_queues.append(with_rank)

    ratios = [d.core_ratio, d.complementary_ratio, d.exploration_ratio]
    total = sum(len(q) for q in bucket_queues)
    if total == 0:
        return []

    assigned = [0, 0, 0]
    cursors = [0, 0, 0]
    safe_ratios = [r_ if r_ > 0 else 1e-6 for r_ in ratios]
    ordered: List[Tuple[Dict[str, Any], CompatibilityResult, float]] = []
    while len(ordered) < total:
        best_i = None
        best_key = None
        for i, q in enumerate(bucket_queues):
            if cursors[i] >= len(q):
                continue
            key = (assigned[i] + 1) / safe_ratios[i]
            if best_key is None or key < best_key:
                best_key = key
                best_i = i
        if best_i is None:
            break
        ordered.append(bucket_queues[best_i][cursors[best_i]])
        cursors[best_i] += 1
        assigned[best_i] += 1

    return ordered
