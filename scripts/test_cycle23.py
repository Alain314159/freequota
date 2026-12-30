#!/usr/bin/env python3
"""Cycle23: weekly classifier, generosity finite/monthly, response3 ISO."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from weekly_report import classify
from trap_fields import expires_points, generosity
from response3_a import contradictions
import datetime

class Cycle23(unittest.TestCase):
    def test_classifier(self):
        self.assertEqual(classify("Correction: free tier removed"), "correction")
        self.assertEqual(classify("Free tier removed (verified on pricing page)"), "free_removed")
        self.assertEqual(classify("Verified: quota cut from 100 to 50 per month"), "free_worsened")
        self.assertEqual(classify("Added note: card required for signup, verified"), "correction")
        self.assertEqual(classify("Now requires a credit card for the free tier"), "card")
        self.assertEqual(classify("Price increased from $10 to $12"), "price")
        self.assertEqual(classify("anything", "correction"), "correction")

    def test_generosity(self):
        self.assertEqual(expires_points(None, "100 credits per month"), 15)
        self.assertEqual(expires_points(None, "10 prompts daily"), 10)
        finite = {"has_free_tier": True, "free_tier": "300 credits total, finite, no renewals",
                  "expires": "finite", "card_required": False}
        standing = {"has_free_tier": True, "free_tier": "100 per month",
                    "expires": "monthly reset", "card_required": False}
        self.assertLess(generosity(finite)[0], generosity(standing)[0])
        alai = {"has_free_tier": True,
                "free_tier": "unlimited presentations, 300 AI credits with no renewals",
                "expires": "AI credits finite: 300 with no renewals", "card_required": False}
        self.assertLess(generosity(alai)[0], generosity(standing)[0] + 20)

    def test_bare_iso_contradiction(self):
        rows = [{"id": "x", "benchmark": "b", "benchmark_source_url": None,
                 "expires": "2020-01-01", "has_free_tier": True, "free_tier": "x",
                 "source_url": "https://example.com"}]
        out = contradictions(rows, today=datetime.date(2026, 12, 30))
        self.assertEqual(len(out), 2)

if __name__ == "__main__":
    unittest.main()
