import unittest
from datetime import date
from trap_fields import generosity, freshness, trap_entry

BASE = {"id": "x", "has_free_tier": True, "card_required": False,
        "expires": "never", "verified_at": "2026-12-29",
        "source_url": "https://example.com/pricing"}


class TrapFields(unittest.TestCase):
    def test_unknown_stays_null(self):
        e = trap_entry(BASE)
        for k in ("over_limit_behavior", "auto_sleep_free",
                  "phone_required", "cons", "dropped_reason"):
            self.assertIsNone(e[k])

    def test_no_free_tier_no_score(self):
        self.assertEqual(generosity({**BASE, "has_free_tier": False}), (None, 0))

    def test_unknown_components_drop_coverage_not_score(self):
        # Ciclo11: known points only, never rescaled to 100 at
        # partial coverage (40 standing + 20 no-card + 20 never).
        score, cov = generosity(BASE)
        self.assertEqual(score, 80)
        self.assertEqual(cov, 0.8)  # commercial/ads/training unknown
        e = trap_entry(BASE)
        self.assertEqual(e["generosity_score_min"], 80)
        self.assertEqual(e["generosity_score_max"], 100)
        self.assertEqual(e["generosity_basis"], "terms_not_quota")

    def test_card_required_lowers_score(self):
        score, _ = generosity({**BASE, "card_required": True})
        self.assertEqual(score, 60)  # 40 + 0 card + 20 never, no rescale

    def test_freshness_half_life_and_review_due(self):
        fresh, due = freshness(BASE, today=date(2027, 3, 29))
        self.assertEqual(fresh, 50)
        self.assertEqual(due, "2027-03-29")


if __name__ == "__main__":
    unittest.main()
