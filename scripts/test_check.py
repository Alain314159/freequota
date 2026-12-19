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


class BotRegressionNoiseNoFlag(unittest.TestCase):
    """191-flag triage (93d340f): 179 noise. Each noise class must
    extract identically / compare canonically equal, i.e. raise no
    flag. Fixtures model the real diff shapes in the pre-triage
    pending-flags.json (compact JSON-LD re-emitted spaced with keys
    reordered, excerpts truncated at shifted points, counters)."""

    BODY = ("<p>Free plan: 100 requests per month</p>"
            "<p>Pro $12/month</p>")

    def assert_no_flag(self, html_a, html_b):
        a, b = check.extract_text(html_a), check.extract_text(html_b)
        self.assertEqual(a, b)
        self.assertEqual(check.canonical_for_compare(a),
                         check.canonical_for_compare(b))
        self.assertEqual(check.diff_snippet(a, b),
                         "(no token diff after normalization)")

    def test_jsonld_key_reordering(self):
        # Dominant real shape: compact, name/url before description ->
        # spaced, description before name/url, same content.
        self.assert_no_flag(
            page('{"@context":"https://schema.org","@type":"WebPage",'
                 '"name":"Pricing","url":"https://svc.example/pricing",'
                 '"description":"Compare the Free and Pro plans. '
                 'Paid plans start at $12 per month."}', body="Free plan"),
            page('{"@context": "https://schema.org", "@type": "WebPage", '
                 '"description": "Compare the Free and Pro plans. '
                 'Paid plans start at $12 per month.", '
                 '"name": "Pricing", '
                 '"url": "https://svc.example/pricing"}', body="Free plan"))

    def test_jsonld_whitespace_and_indentation(self):
        self.assert_no_flag(
            page('{"@type":"SoftwareApplication","name":"Svc",'
                 '"offers":{"@type":"Offer","price":12,'
                 '"priceCurrency":"USD"}}', body="Free plan"),
            page('{\n  "@type": "SoftwareApplication",\n'
                 '  "name": "Svc",\n  "offers": {\n'
                 '    "@type": "Offer",\n    "price": 12,\n'
                 '    "priceCurrency": "USD"\n  }\n}', body="Free plan"))

    def test_jsonld_nested_graph_key_reordering(self):
        self.assert_no_flag(
            page('{"@context":"https://schema.org","@graph":['
                 '{"@type":"Organization","name":"Svc",'
                 '"url":"https://svc.example/"},'
                 '{"@type":"WebPage","name":"Pricing"}]}', body="Free plan"),
            page('{"@graph": [{"name": "Svc", "@type": "Organization", '
                 '"url": "https://svc.example/"}, '
                 '{"name": "Pricing", "@type": "WebPage"}], '
                 '"@context": "https://schema.org"}', body="Free plan"))

    def test_jsonld_volatile_counters_and_dates(self):
        self.assert_no_flag(
            page('{"name":"Svc","aggregateRating":{"ratingValue":4.9,'
                 '"reviewCount":9390},"viewCount":1240583,'
                 '"dateModified":"2026-12-18","offers":{"price":12}}',
                 body="Free plan"),
            page('{"name":"Svc","aggregateRating":{"ratingValue":5.0,'
                 '"reviewCount":9397},"viewCount":1298110,'
                 '"dateModified":"2026-12-19","offers":{"price":12}}',
                 body="Free plan"))

    def test_excerpt_truncation_shift_same_content_no_flag(self):
        # Reformatted JSON-LD shifts where the 4000-char pricing
        # excerpt truncates; excerpts differ, content does not, and
        # the canonical snapshot comparison must not flag.
        import json
        desc = ("Free plan details and pricing information for "
                "every team size. ") * 90
        old_ld = json.dumps({"@type": "WebPage", "name": "Pricing",
                             "description": desc}, separators=(",", ":"))
        old_text = (old_ld + "\nFree plan: 100 requests per month"
                    "\nPro $12/month")
        new_ld = json.dumps({"description": desc, "name": "Pricing",
                             "@type": "WebPage"}, indent=2)
        new_html = ('<html><head><script type="application/ld+json">'
                    + new_ld + "</script></head><body>" + self.BODY
                    + "</body></html>")
        new_text = check.extract_text(new_html)
        self.assertNotEqual(check.pricing_excerpt(old_text),
                            check.pricing_excerpt(new_text))
        self.assertEqual(check.canonical_for_compare(old_text),
                         check.canonical_for_compare(new_text))

    def test_menu_line_reordering(self):
        menu_a = ("<ul><li>Product features</li><li>Customer stories</li>"
                  "<li>Help center</li><li>Company blog</li></ul>")
        menu_b = ("<ul><li>Company blog</li><li>Help center</li>"
                  "<li>Customer stories</li><li>Product features</li></ul>")
        self.assert_no_flag(f"<html><body>{menu_a}{self.BODY}</body></html>",
                            f"<html><body>{menu_b}{self.BODY}</body></html>")

    def test_nav_menu_reordering(self):
        self.assert_no_flag(
            f"<html><body><nav>Pricing Features Blog</nav>"
            f"{self.BODY}</body></html>",
            f"<html><body><nav>Blog Pricing Features</nav>"
            f"{self.BODY}</body></html>")

    def test_whitespace_only_changes(self):
        self.assert_no_flag(
            "<html><body>\n  <p>Free plan:   100\n"
            "     requests\tper month</p>\n\n\n"
            "  <p>Pro $12/month</p>\n</body></html>",
            f"<html><body>{self.BODY}</body></html>")

    def test_volatile_user_counter(self):
        self.assert_no_flag(
            f"<html><body>{self.BODY}"
            "<p>31,632 users joined in the last 7 days</p></body></html>",
            f"<html><body>{self.BODY}"
            "<p>29,201 users joined in the last 7 days</p></body></html>")

    def test_volatile_view_counter(self):
        self.assert_no_flag(
            f"<html><body>{self.BODY}<p>1,240,583 views</p></body></html>",
            f"<html><body>{self.BODY}<p>1,298,110 views</p></body></html>")

    def test_volatile_rating_and_review_counter(self):
        self.assert_no_flag(
            f"<html><body>{self.BODY}"
            "<p>Rated 4.9 from 9,390 reviews</p></body></html>",
            f"<html><body>{self.BODY}"
            "<p>Rated 5.0 from 9,397 reviews</p></body></html>")

    def test_volatile_dates(self):
        self.assert_no_flag(
            f"<html><body>{self.BODY}"
            "<p>Last updated December 18, 2026</p>"
            "<p>Updated 2 hours ago</p></body></html>",
            f"<html><body>{self.BODY}"
            "<p>Last updated December 19, 2026</p>"
            "<p>Updated 5 hours ago</p></body></html>")

    def test_copyright_year_change(self):
        self.assert_no_flag(
            f"<html><body>{self.BODY}"
            "<p>© 2026 Svc Inc. All rights reserved.</p></body></html>",
            f"<html><body>{self.BODY}"
            "<p>© 2027 Svc Inc. All rights reserved.</p></body></html>")

    def test_copyright_year_range_change(self):
        self.assert_no_flag(
            f"<html><body>{self.BODY}"
            "<p>© 2020-2026 Svc Inc</p></body></html>",
            f"<html><body>{self.BODY}"
            "<p>© 2020-2027 Svc Inc</p></body></html>")


class BotRegressionRealStillFlags(unittest.TestCase):
    """The 9 real flags' classes: normalization must never swallow a
    price/limit/card change, even mixed with proven noise."""

    def assert_flags(self, html_a, html_b):
        a, b = check.extract_text(html_a), check.extract_text(html_b)
        self.assertNotEqual(a, b)
        self.assertNotEqual(check.canonical_for_compare(a),
                            check.canonical_for_compare(b))

    def test_price_change_12_to_14(self):
        self.assert_flags("<body><p>Pro $12/month</p></body>",
                          "<body><p>Pro $14/month</p></body>")

    def test_price_change_in_jsonld_offers(self):
        self.assert_flags(page('{"offers":{"price":12}}', body="Free plan"),
                          page('{"offers":{"price":14}}', body="Free plan"))

    def test_free_limit_minutes_5_to_3(self):
        self.assert_flags(
            "<body><p>Free plan includes 5 minutes of video "
            "per month</p></body>",
            "<body><p>Free plan includes 3 minutes of video "
            "per month</p></body>")

    def test_free_limit_credits_1000_to_500(self):
        self.assert_flags("<body><p>Free: 1000 credits per month</p></body>",
                          "<body><p>Free: 500 credits per month</p></body>")

    def test_free_tier_removed(self):
        self.assert_flags(
            "<body><p>Free plan $0 forever</p><p>Pro $12/month</p></body>",
            "<body><p>Pro $12/month</p>"
            "<p>Enterprise: contact sales</p></body>")

    def test_card_required_wording_change(self):
        self.assert_flags(
            "<body><p>Free plan. No credit card required.</p></body>",
            "<body><p>Free plan. Credit card required.</p></body>")

    def test_quota_number_change(self):
        self.assert_flags(
            "<body><p>Free quota: 10,000 requests per month</p></body>",
            "<body><p>Free quota: 5,000 requests per month</p></body>")

    def test_jsonld_reorder_plus_price_change_still_flags(self):
        self.assert_flags(
            page('{"name":"Pricing","offers":{"price":12}}',
                 body="Free plan"),
            page('{ "offers": {"price": 14}, "name": "Pricing" }',
                 body="Free plan"))

    def test_counter_churn_plus_limit_change_still_flags(self):
        self.assert_flags(
            "<body><p>9,390 reviews</p>"
            "<p>Free limit: 100 requests per month</p></body>",
            "<body><p>9,397 reviews</p>"
            "<p>Free limit: 50 requests per month</p></body>")

    def test_counter_shaped_limit_views_per_month_flags(self):
        # Counter noun, limit context: the veto must keep the number.
        self.assert_flags(
            "<body><p>Free plan includes 1,000 views per month</p></body>",
            "<body><p>Free plan includes 500 views per month</p></body>")

    def test_counter_shaped_limit_users_included_flags(self):
        self.assert_flags("<body><p>100 users included</p></body>",
                          "<body><p>50 users included</p></body>")

    def test_menu_reorder_with_plan_values_flags(self):
        # Same lines, values swapped between plans positionally:
        # menu sorting must not equate these.
        a = ("<body><ul><li>Free plan</li><li>100 requests</li>"
             "<li>Pro plan</li><li>1000 requests</li></ul></body>")
        b = ("<body><ul><li>Free plan</li><li>1000 requests</li>"
             "<li>Pro plan</li><li>100 requests</li></ul></body>")
        self.assert_flags(a, b)

    def test_copyright_range_plus_price_flags(self):
        self.assert_flags(
            "<body><p>© 2020-2026 Svc Inc. Pro $12/month</p></body>",
            "<body><p>© 2020-2027 Svc Inc. Pro $14/month</p></body>")

    def test_old_snapshot_noise_canonical_no_flag(self):
        # Snapshot stored before counter/menu/copyright normalization
        # must compare canonically equal to a fresh extraction.
        old = ("Product features\nCustomer stories\nHelp center\n"
               "Company blog\nFree plan: 100 requests per month\n"
               "Pro $12/month\n31,632 users joined in the last 7 days\n"
               "© 2020-2026 Svc Inc")
        new = check.extract_text(
            "<html><body><ul><li>Company blog</li><li>Help center</li>"
            "<li>Customer stories</li><li>Product features</li></ul>"
            "<p>Free plan: 100 requests per month</p>"
            "<p>Pro $12/month</p>"
            "<p>29,201 users joined in the last 7 days</p>"
            "<p>© 2020-2027 Svc Inc</p></body></html>")
        self.assertEqual(check.canonical_for_compare(old),
                         check.canonical_for_compare(new))


if __name__ == "__main__":
    unittest.main(verbosity=2)
