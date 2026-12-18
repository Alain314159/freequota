#!/usr/bin/env python3
"""Unit tests for scripts/check.py (stdlib unittest, no network).

Run: python3 scripts/test_check.py
"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402


def page(ldjson, body="Free plan: 100 requests per month"):
    return (f"<html><body><p>{body}</p>"
            f'<script type="application/ld+json">{ldjson}</script>'
            "</body></html>")


class VolatileJsonLd(unittest.TestCase):
    def test_review_count_only_change_extracts_identically(self):
        a = check.extract_text(page(
            '{"offers":{"price":10},"aggregateRating":'
            '{"reviewCount":9390,"ratingValue":4.9},'
            '"dateModified":"2026-01-01","image":"https://x/a.png"}'))
        b = check.extract_text(page(
            '{"offers":{"price":10},"aggregateRating":'
            '{"reviewCount":9397,"ratingValue":5.0},'
            '"dateModified":"2026-12-18","image":"https://x/b.png"}'))
        self.assertEqual(a, b)

    def test_price_change_in_ldjson_still_visible(self):
        a = check.extract_text(page('{"offers":{"price":10}}'))
        b = check.extract_text(page('{"offers":{"price":20}}'))
        self.assertNotEqual(a, b)

    def test_old_snapshot_canonical_compare_no_flag_flood(self):
        old = 'Free plan\n{"reviewCount": 9390, "offers": {"price": 10}}'
        new = check.extract_text(page(
            '{"offers":{"price":10},"reviewCount":9999}',
            body="Free plan"))
        self.assertEqual(check.canonical_for_compare(old),
                         check.canonical_for_compare(new))

    def test_hidden_and_template_excluded(self):
        html = ("<body><p>Free plan 100 requests</p>"
                "<div hidden>secret limit 1</div>"
                "<div style='display:none'>secret 2</div>"
                "<template>secret 3</template></body>")
        text = check.extract_text(html)
        self.assertNotIn("secret", text)
        self.assertIn("Free plan", text)

    def test_malformed_skip_tags_do_not_leak(self):
        html = ("<body><nav>menu pricing</nav></div>"
                "<p>Free plan 100 requests</p></body>")
        self.assertNotIn("menu", check.extract_text(html))


class TokenDiff(unittest.TestCase):
    def test_changed_token_visible_in_giant_line(self):
        old = '{"a":"' + "x " * 500 + '","price":10}'
        new = '{"a":"' + "x " * 500 + '","price":20}'
        diff = check.diff_snippet(old, new)
        self.assertIn('"price":20}', diff)
        self.assertLessEqual(len(diff), 2000)


class ShrinkGuard(unittest.TestCase):
    def test_shrink_rejected(self):
        old = "Free plan limit 100 requests per month. " * 50
        self.assertIsNotNone(check.shrink_reason(old, "Loading app shell"))

    def test_lost_pricing_hints_rejected(self):
        old = "\n".join(["Free plan with 100 requests"] * 5
                        + ["filler text here"] * 40)
        new = "\n".join(["Welcome to our product"] * 45)
        self.assertIsNotNone(check.shrink_reason(old, new))

    def test_normal_change_passes(self):
        old = "Free plan limit 100 requests per month. " * 50
        new = "Free plan limit 50 requests per month. " * 50
        self.assertIsNone(check.shrink_reason(old, new))


class QueueLifecycle(unittest.TestCase):
    def test_supersede_expire_priority(self):
        pending = [
            {"service_id": "a", "date": "2026-12-17",
             "old_excerpt": "free 100", "new_excerpt": "free 100"},
            {"service_id": "a", "date": "2026-12-18",
             "old_excerpt": "free 100 requests",
             "new_excerpt": "free 50 requests limit"},
            {"service_id": "b", "date": "2026-01-01",
             "old_excerpt": "x", "new_excerpt": "y"},
            {"service_id": "c", "date": "2026-12-18",
             "old_excerpt": "hello world", "new_excerpt": "hello there"},
        ]
        kept, stats = check.prune_pending(pending, date(2026, 12, 18))
        self.assertEqual([e["service_id"] for e in kept], ["a", "c"])
        self.assertEqual(stats, {"superseded": 1, "expired": 1})
        self.assertGreater(kept[0]["priority"], kept[1]["priority"])


class Guards(unittest.TestCase):
    def test_baseline_requires_confirmation(self):
        self.assertEqual(check.main(["--baseline"]), 2)

    def test_malformed_service_isolated(self):
        sid, fetched, error = check.check_one({"name": "broken"})
        self.assertIsNone(fetched)
        self.assertIn("malformed", error)


class ExtractorMigration(unittest.TestCase):
    def test_hidden_removal_is_unchanged(self):
        old = ("Free plan 100 requests per month\n"
               "hidden menu pricing features blog login signup\n" * 3)
        new = "Free plan 100 requests per month"
        self.assertTrue(check.extractor_migration_unchanged(old, new))

    def test_limit_change_vetoes_migration(self):
        old = "Free plan 100 requests per month\nhidden chrome words here"
        new = "Free plan 50 requests per month"
        self.assertFalse(check.extractor_migration_unchanged(old, new))

    def test_price_change_vetoes_migration(self):
        old = "Pro plan $12/month\nhidden chrome words here"
        new = "Pro plan $10/month"
        self.assertFalse(check.extractor_migration_unchanged(old, new))

    def test_unrelated_page_not_migrated(self):
        old = "Free plan 100 requests per month"
        new = "Completely different marketing copy about widgets"
        self.assertFalse(check.extractor_migration_unchanged(old, new))


if __name__ == "__main__":
    unittest.main(verbosity=2)
