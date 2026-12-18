#!/usr/bin/env python3
"""Tests: python3 -m unittest scripts.test_system_improvements
(or python3 scripts/test_system_improvements.py)"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import system_improvements as si

TODAY = date(2026, 12, 18)
FULL = {"id": "x", "name": "X", "tagline": "t", "free_tier": "10 credits",
        "card_required": False, "expires": "never", "paid_from": "$5/mo",
        "notes": "n", "use_cases": ["chat"], "access_type": "api",
        "url": "https://x.example", "source_url": "https://x.example/pricing",
        "check_url": "https://x.example/docs", "verified_at": "2026-12-17"}


class Confidence(unittest.TestCase):
    def test_full_fresh_is_100_high(self):
        c = si.confidence(FULL, TODAY)
        self.assertEqual((c["score"], c["tier"]), (100, "high"))
        self.assertEqual(c["missing_core_fields"], [])

    def test_nulls_and_placeholders_lose_completeness(self):
        e = dict(FULL, card_required=None, expires=None, paid_from="unknown")
        c = si.confidence(e, TODAY)
        self.assertLess(c["factors"]["completeness"], 40)
        self.assertEqual(set(c["missing_core_fields"]),
                         {"card_required", "expires", "paid_from"})

    def test_false_bool_is_information(self):
        self.assertNotIn("card_required",
                         si.confidence(FULL, TODAY)["missing_core_fields"])

    def test_old_and_future_dates_lose_recency(self):
        self.assertEqual(si.confidence(dict(FULL, verified_at="2020-01-01"),
                                       TODAY)["factors"]["recency"], 0)
        self.assertEqual(si.confidence(dict(FULL, verified_at="2027-01-01"),
                                       TODAY)["factors"]["recency"], 0)
        self.assertEqual(si.confidence(dict(FULL, verified_at="junk"),
                                       TODAY)["age_days"], None)

    def test_no_source_loses_source_points(self):
        c = si.confidence(dict(FULL, source_url="http://x.example",
                               check_url=None), TODAY)
        self.assertEqual(c["factors"]["source"], 5)  # url only


class Staleness(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual([si.staleness_tier(a) for a in
                          (0, 30, 31, 90, 91, 180, 181, None, -1)],
                         ["fresh", "fresh", "aging", "aging", "stale",
                          "stale", "critical", "unknown", "unknown"])


class Relevance(unittest.TestCase):
    def test_identical_is_zero(self):
        self.assertEqual(si.diff_relevance("free tier 10 credits",
                                           "free tier 10 credits"), 0)
        self.assertEqual(si.diff_relevance("", ""), 0)

    def test_removal_and_number_change_scores_high(self):
        score = si.diff_relevance("Free plan: 100 credits per month",
                                  "Free plan removed. Pricing: $20 per month")
        self.assertGreaterEqual(score, 40)
        self.assertIn("removed", si.relevance_reasons(
            "Free plan: 100 credits", "Free plan removed"))

    def test_empty_baseline_is_uncomparable_not_max(self):
        self.assertEqual(si.diff_relevance("", "free tier removed $99"), 40)
        self.assertEqual(si.relevance_reasons("", "x"),
                         ["no baseline excerpt to diff"])

    def test_cosmetic_diff_scores_low(self):
        self.assertLess(si.diff_relevance("Welcome to our site, hello",
                                          "Welcome to our site, hi there"), 20)

    def test_capped_at_100(self):
        old = " ".join(si.RELEVANCE_KEYWORDS) + " 1 2 3 4 5 6 7 8 9 10"
        self.assertLessEqual(si.diff_relevance(old, "nothing"), 100)


class QueueAndDigest(unittest.TestCase):
    def scored(self):
        entries = [dict(FULL, id="new", verified_at="2026-12-18"),
                   dict(FULL, id="old", verified_at="2025-01-01"),
                   dict(FULL, id="mid", verified_at="2026-06-01")]
        out = []
        for e in entries:
            c = si.confidence(e, TODAY)
            out.append({"id": e["id"], "name": e["id"], "category": "x",
                        "source_url": e["source_url"], **c,
                        "staleness": si.staleness_tier(c["age_days"])})
        return out

    def test_queue_oldest_first_with_reasons(self):
        q = si.build_queue(self.scored(), 2)
        self.assertEqual([x["id"] for x in q], ["old", "mid"])
        self.assertIn("staleness:critical", q[0]["reasons"])

    def test_digest_is_issue_ready_markdown(self):
        text = si.build_digest(self.scored(), TODAY, 7)
        for needle in ("weekly alert digest", "Confirmed changes",
                       "Pending flags by diff relevance",
                       "re-verification queue"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
