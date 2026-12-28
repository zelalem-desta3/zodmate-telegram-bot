"""Tests for the intelligent compatibility matching engine.

Covers the scenarios called for in the engineering spec: purpose
alignment/mismatch, interest similarity (exact/semantic/complementary),
one-sided age and purpose compatibility, missing-data handling, discovery
diversity, VIP fairness, and compatibility-cache invalidation on profile
change.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

BOT_ROOT = Path(__file__).resolve().parent.parent
if str(BOT_ROOT) not in sys.path:
    sys.path.insert(0, str(BOT_ROOT))

from database import Database  # noqa: E402
from services.matching_engine import (  # noqa: E402
    DiversityConfig,
    age_compatibility,
    compute_compatibility,
    interest_compatibility,
    purpose_compatibility,
    rank_candidates,
)


def _user(**overrides):
    base = {
        "id": overrides.get("id", 1),
        "age": 25,
        "min_pref_age": 20,
        "max_pref_age": 35,
        "city": "Addis Ababa",
        "purposes": ["serious_relationship"],
        "interests": ["Coffee", "Music"],
        "bio": "Hello",
        "photo_file_id": "p1",
        "communication_pref": "",
        "is_vip_active": False,
    }
    base.update(overrides)
    return base


class PurposeCompatibilityTests(unittest.TestCase):
    def test_two_users_highly_compatible_intentions(self) -> None:
        score, shared = purpose_compatibility(
            ["serious_relationship"], ["serious_relationship"]
        )
        self.assertEqual(score, 100)
        self.assertEqual(shared, ["serious_relationship"])

    def test_two_users_incompatible_intentions(self) -> None:
        score, shared = purpose_compatibility(["serious_relationship"], ["sex_only"])
        self.assertLess(score, 20)
        self.assertEqual(shared, [])

    def test_missing_purposes_excluded_not_penalized(self) -> None:
        score, shared = purpose_compatibility([], ["serious_relationship"])
        self.assertIsNone(score)


class InterestCompatibilityTests(unittest.TestCase):
    def test_strong_shared_interests_exact_match(self) -> None:
        score, shared, complementary = interest_compatibility(
            ["Coffee", "Music"], ["Coffee", "Travel"]
        )
        self.assertIn("Coffee", shared)
        self.assertGreater(score, 30)

    def test_complementary_interests_with_few_exact_matches(self) -> None:
        # Photography (arts) and Traveling (outdoor) are a known
        # complementary pairing even with zero exact or semantic overlap.
        score, shared, complementary = interest_compatibility(
            ["Photography"], ["Traveling"]
        )
        self.assertEqual(shared, [])
        self.assertTrue(complementary)
        self.assertGreater(score, 0)
        self.assertLess(score, 60)

    def test_semantic_matching_same_category_different_terms(self) -> None:
        score, shared, complementary = interest_compatibility(
            ["Hiking"], ["Mountain Trekking"]
        )
        self.assertEqual(shared, [])
        self.assertGreater(score, 0)

    def test_missing_interests_excluded_not_penalized(self) -> None:
        score, shared, complementary = interest_compatibility([], ["Coffee"])
        self.assertIsNone(score)


class AgeCompatibilityTests(unittest.TestCase):
    def test_close_ages_score_high(self) -> None:
        score, a_ok, b_ok = age_compatibility(25, 26, 20, 35, 20, 35)
        self.assertGreaterEqual(score, 90)
        self.assertTrue(a_ok and b_ok)

    def test_one_sided_age_preference_acceptance(self) -> None:
        # A accepts B's age, but B's own stated range does not include A.
        score, a_accepts_b, b_accepts_a = age_compatibility(
            25, 40, 20, 45, 30, 50
        )
        self.assertTrue(a_accepts_b)
        self.assertFalse(b_accepts_a)


class ReciprocalCompatibilityTests(unittest.TestCase):
    def test_compatible_ages_but_incompatible_intentions(self) -> None:
        a = _user(age=25, purposes=["serious_relationship"], interests=["Coffee"])
        b = _user(age=26, purposes=["sex_only"], interests=["Coffee"])
        result = compute_compatibility(a, b)
        self.assertLessEqual(result.purpose_compatibility, 20)
        # Overall score should be pulled down meaningfully by the purpose
        # mismatch even though interests and age are fine -- it should not
        # look like a strong ("core tier") match.
        self.assertLess(result.compatibility_score, 65)

    def test_one_sided_relationship_compatibility_is_penalized(self) -> None:
        # From A's perspective, B looks fine. But B has an explicit,
        # non-overlapping purpose set that drags B's own directional score
        # down, and the geometric mean must reflect that asymmetry.
        a = _user(id=1, purposes=["serious_relationship", "friend_zone"], interests=["Coffee", "Music"])
        b = _user(id=2, purposes=["sex_only"], interests=["Coffee", "Music"])
        symmetric = compute_compatibility(
            _user(id=1, purposes=["serious_relationship"], interests=["Coffee"]),
            _user(id=2, purposes=["serious_relationship"], interests=["Coffee"]),
        )
        asymmetric = compute_compatibility(a, b)
        self.assertLess(asymmetric.compatibility_score, symmetric.compatibility_score)

    def test_sparse_profile_is_not_penalized_for_missing_fields(self) -> None:
        rich = _user(id=1)
        sparse = _user(id=2, bio=None, photo_file_id=None, communication_pref=None)
        result = compute_compatibility(rich, sparse)
        # Missing bio/photo/communication_pref should reduce *confidence*,
        # not crash or zero out the score.
        self.assertGreater(result.compatibility_score, 0)
        self.assertLessEqual(result.confidence, 1.0)

    def test_cold_start_user_with_minimal_profile_still_scores(self) -> None:
        a = _user(id=1)
        cold = {
            "id": 2,
            "age": 25,
            "min_pref_age": 20,
            "max_pref_age": 35,
            "city": None,
            "purposes": [],
            "interests": [],
            "bio": None,
            "photo_file_id": None,
            "communication_pref": None,
            "is_vip_active": False,
        }
        result = compute_compatibility(a, cold)
        self.assertIsInstance(result.compatibility_score, int)
        self.assertGreaterEqual(result.compatibility_score, 0)


class DiscoveryDiversityTests(unittest.TestCase):
    def test_diversity_mixes_buckets_instead_of_pure_sort(self) -> None:
        viewer = _user(id=0, purposes=["serious_relationship"], interests=["Coffee", "Music"])
        candidates = []
        # 10 near-identical "core" candidates
        for i in range(1, 11):
            candidates.append(
                _user(id=i, purposes=["serious_relationship"], interests=["Coffee", "Music"])
            )
        # 3 "exploration" candidates with no overlap at all
        for i in range(11, 14):
            candidates.append(
                _user(id=i, purposes=["sex_only"], interests=["Gaming"])
            )
        ranked = rank_candidates(
            viewer,
            candidates,
            diversity=DiversityConfig(core_ratio=0.6, complementary_ratio=0.2, exploration_ratio=0.2),
            vip_boost_enabled=False,
        )
        self.assertEqual(len(ranked), 13)
        top_ids = [c["id"] for c, _, _ in ranked[:5]]
        # At least one exploration-tier candidate should be reachable near
        # the top instead of being buried after all 10 core candidates.
        self.assertTrue(any(i >= 11 for i in top_ids))

    def test_vip_boost_never_changes_compatibility_only_rank(self) -> None:
        viewer = _user(id=0)
        plain = _user(id=1, is_vip_active=False)
        vip = _user(id=2, is_vip_active=True)
        ranked = rank_candidates(viewer, [plain, vip], vip_boost_enabled=True)
        # VIP should rank first...
        self.assertEqual(ranked[0][0]["id"], 2)
        # ...but their *compatibility_score* must be identical, since VIP
        # must never manufacture compatibility, only exposure.
        plain_result = [r for c, r, _ in ranked if c["id"] == 1][0]
        vip_result = [r for c, r, _ in ranked if c["id"] == 2][0]
        self.assertEqual(plain_result.compatibility_score, vip_result.compatibility_score)


class CompatibilityCacheIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = Database(":memory:")
        self.db.init_db()

    def _member(self, tg_id, name, age, gender, interested_in, **extra):
        self.db.upsert_user_start(tg_id, telegram_username=f"user_{tg_id}")
        return self.db.update_user_fields(
            tg_id,
            accepted_privacy=1,
            display_name=name,
            age=age,
            gender=gender,
            interested_in=interested_in,
            city="Addis Ababa",
            bio="Hi",
            purposes=extra.pop("purposes", ["serious_relationship"]),
            interests=extra.pop("interests", ["Coffee", "Music"]),
            min_pref_age=20,
            max_pref_age=40,
            registration_complete=1,
            verification_status=extra.pop("verification_status", "approved"),
            **extra,
        )

    def test_explanation_is_cached_then_invalidated_on_profile_change(self) -> None:
        a = self._member(5001, "A", 25, "man", "women")
        b = self._member(5002, "B", 26, "woman", "men")

        explanation = self.db.get_match_explanation(a["id"], b["id"])
        self.assertIsNotNone(explanation)
        self.assertIn("compatibility_score", explanation)

        cached = self.db.get_cached_compatibility(a["id"], b["id"])
        self.assertIsNotNone(cached)

        # Changing B's interests must invalidate any cached score involving B.
        self.db.update_user_fields(5002, interests=["Gaming"])
        cached_after = self.db.get_cached_compatibility(a["id"], b["id"])
        self.assertIsNone(cached_after)

    def test_discovery_still_respects_hard_eligibility_with_engine_on(self) -> None:
        seeker = self._member(6001, "Seeker", 27, "man", "women")
        self._member(6002, "Unverified", 25, "woman", "men", verification_status="unsubmitted")
        candidate = self.db.get_next_discovery_candidate(seeker["id"])
        self.assertIsNone(candidate)

    def test_legacy_scoring_kill_switch_still_works(self) -> None:
        seeker = self._member(7001, "Seeker", 27, "man", "women")
        match = self._member(7002, "Match", 26, "woman", "men")
        self.db.set_platform_setting(999999, "intelligent_matching_enabled", "0")
        candidate = self.db.get_next_discovery_candidate(seeker["id"])
        self.assertIsNotNone(candidate)
        self.assertEqual(candidate["id"], match["id"])


if __name__ == "__main__":
    unittest.main()
