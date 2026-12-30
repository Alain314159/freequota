#!/usr/bin/env python3
"""Cycle20: offer_type finite shapes, generosity expiry, regions/Cuba,
contradictions, changes type. Run: python3 -m unittest scripts.test_cycle20"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from export_dataset import offer_type  # noqa: E402
from trap_fields import expires_points  # noqa: E402
from structured_fields import region_fields  # noqa: E402
from ia4a import contradictions  # noqa: E402

SERVICES = json.loads((ROOT / "data/services.json").read_text())
BY = {s["id"]: s for s in SERVICES}
CHANGES = json.loads((ROOT / "data/changes.json").read_text())


class Cycle20Test(unittest.TestCase):
    def test_finite_shapes_not_recurring_free(self):
        # cycle21: finite shapes are finite_free, never unknown/recurring
        for sid in ("daytona",  # cohere: trial_credit since cycle25
                    "alibaba-qwen-model-studio", "nebius-ai-studio",
                    "claap", "fellow", "siliconflow", "dora-ai",
                    "presentations-ai", "cline"):
            self.assertEqual(offer_type(BY[sid]), "finite_free", sid)
        self.assertFalse([s["id"] for s in SERVICES
                          if s.get("has_free_tier")
                          and offer_type(s) == "unknown"])
        for sid in ("fly-io", "v0-by-vercel", "fireflies-ai"):
            self.assertEqual(offer_type(BY[sid]), "recurring_free", sid)

    def test_generosity_expiry_substrings(self):
        self.assertEqual(expires_points("indefinitely"), 20)
        self.assertEqual(expires_points("valid 90 days"), 0)
        self.assertEqual(expires_points("one year"), 0)
        self.assertEqual(expires_points("does not reset"), 0)
        self.assertEqual(expires_points("never resets"), 0)
        self.assertEqual(expires_points("never renews"), 0)
        self.assertEqual(expires_points("monthly reset"), 15)
        self.assertEqual(expires_points("never", "$5 credits total, does not renew"), 0)
        self.assertEqual(expires_points("never after trial ends"), 10)
        self.assertEqual(expires_points("weekly reset"), 12)

    def test_cuba_exclusions_from_restriction_sentences(self):
        for sid in ("chatgpt-app", "claude-app", "gemini-app",
                    "anthropic-api", "openai-api", "google-gemini-api",
                    "descript-app", "wix-ai", "khanmigo", "zapier"):
            self.assertIn("CU", region_fields(BY[sid])["excluded_countries"], sid)
        for sid in ("github-actions", "firebase", "supabase", "netlify",
                    "perplexity-app"):
            self.assertNotIn("CU", region_fields(BY[sid])["excluded_countries"], sid)

    def test_no_contradictions_and_changes_typed(self):
        self.assertEqual([c for s in SERVICES for c in contradictions(s)], [])
        self.assertTrue(all(c.get("type") in ("correction", "provider_change")
                            for c in CHANGES))
        dead = [c for c in CHANGES if c["service_id"] not in BY]
        self.assertEqual(len(dead), 6)
        self.assertTrue(all(c.get("historical") for c in dead))


if __name__ == "__main__":
    unittest.main()
