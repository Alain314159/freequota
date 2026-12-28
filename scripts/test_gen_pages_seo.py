#!/usr/bin/env python3
"""Tests for the generated SEO pages: /statistics/ and /changes/2026/.

Run: python3 scripts/test_gen_pages_seo.py
Regenerates the site first, then checks the pages against numbers
recomputed independently from data/*.json.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


class SeoPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "scripts/gen_pages.py"],
                       cwd=ROOT, check=True, capture_output=True, text=True)
        cls.services = json.loads((ROOT / "data/services.json").read_text())
        cls.changes = [c for c in json.loads(
            (ROOT / "data/changes.json").read_text())
            if c.get("type") != "flagged"]
        cls.stats = (SITE / "statistics/index.html").read_text()
        cls.recap = (SITE / "changes/2026/index.html").read_text()

    def test_statistics_numbers_match_dataset(self):
        free = [s for s in self.services if s.get("has_free_tier")]
        no_card = sum(1 for s in free if s.get("card_required") is False)
        card = sum(1 for s in free if s.get("card_required") is True)
        self.assertIn(f"{len(free)} of {len(self.services)} services",
                      self.stats)
        self.assertIn(f"{no_card} free tiers are confirmed", self.stats)
        self.assertIn(f"{card} require a card", self.stats)
        # Unknown card status must be disclosed, not folded into "no card".
        self.assertIn(f"for {len(free) - no_card - card} the official",
                      self.stats)

    def test_recap_counts_and_corrections_excluded(self):
        entries_2026 = [c for c in self.changes
                        if (c.get("date") or "").startswith("2026")]
        self.assertIn(f"{len(entries_2026)} confirmed entries in",
                      self.recap)
        # A real documented cut is listed as an event...
        self.assertIn("Free tier cut: main chat models", self.recap)
        # ...but verification corrections are not dressed up as events.
        self.assertNotIn("Correct starting paid price", self.recap)
        self.assertNotIn("Add verified payment method requirement",
                         self.recap)
        self.assertIn("verification", self.recap)

    def test_pages_discoverable(self):
        sitemap = (SITE / "sitemap.xml").read_text()
        llms = (SITE / "llms.txt").read_text()
        for url in ("/statistics/", "/changes/2026/"):
            self.assertIn(f"https://freequota.pages.dev{url}", sitemap)
            self.assertIn(f"https://freequota.pages.dev{url}", llms)
        changes_page = (SITE / "changes/index.html").read_text()
        self.assertIn('href=\'/changes/2026/\'', changes_page)
        self.assertIn('href=\'/statistics/\'', changes_page)
        for page in (self.stats, self.recap):
            self.assertIn('rel="canonical"', page)
            self.assertIn("application/ld+json", page)


if __name__ == "__main__":
    unittest.main()
