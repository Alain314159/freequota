#!/usr/bin/env python3
"""Unit tests for scripts/check.py (stdlib unittest, no network).

Run: python3 scripts/test_check.py
"""
import gzip
import sys
import tempfile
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
        # Canonical JSON-LD spacing; the changed price is literal.
        self.assertIn('"price": 20}', diff)
        self.assertIn('"price": 10}', diff)
        self.assertLessEqual(len(diff), 2000)


class ExactDiff(unittest.TestCase):
    """Stored-diff regression: the old page-order token windows
    spent the 2,000-char budget on whatever diverged first, so a
    real price/limit change could be truncated out of the stored
    diff entirely (both AI backtests then labelled it noise).
    The exact diff is canonical, price/limit-first, and marks any
    omission as truncated."""

    def test_price_change_literal_despite_insertion_at_top(self):
        # Insertion at the beginning used to shift every window and
        # push the price change past the truncation point.
        filler = [f"Widget feature description number {i} "
                  f"with plenty of marketing words" for i in range(80)]
        old = "\n".join(filler + ["Pro plan $12/month",
                                  "Free plan 100 requests per month"])
        inserted = [f"Seasonal promo announcement {i} "
                    f"with plenty of marketing words" for i in range(80)]
        new = "\n".join(inserted + filler + ["Pro plan $14/month",
                                             "Free plan 100 requests "
                                             "per month"])
        diff, truncated = check.exact_diff(old, new)
        self.assertIn("- pro plan $12/month", diff)
        self.assertIn("+ pro plan $14/month", diff)
        # Price unit first, before the inserted banner lines.
        self.assertLess(diff.index("$14/month"),
                        diff.index("seasonal promo"))
        self.assertLessEqual(len(diff), 2000)
        # Omitted banner lines are marked, never silently dropped.
        self.assertTrue(truncated)
        self.assertIn("more changes truncated", diff)

    def test_limit_change_literal_after_many_changes(self):
        old_lines = [f"Changelog entry {i} describing a widget "
                     f"improvement in detail" for i in range(140)]
        new_lines = [f"Changelog entry {i} describing a gadget "
                     f"improvement in detail" for i in range(140)]
        old = "\n".join(old_lines + ["Free plan: 1000 credits per month"])
        new = "\n".join(new_lines + ["Free plan: 500 credits per month"])
        diff, truncated = check.exact_diff(old, new)
        self.assertIn("- free plan: 1000 credits per month", diff)
        self.assertIn("+ free plan: 500 credits per month", diff)
        self.assertTrue(truncated)
        self.assertLessEqual(len(diff), 2000)

    def test_jsonld_reorder_plus_price_shows_only_price(self):
        old = ('{"@context":"https://schema.org","name":"Pricing",'
               '"description":"Free and Pro plans",'
               '"offers":{"price":12,"priceCurrency":"USD"}}\n'
               'Free plan 100 requests per month')
        new = ('{ "offers": {"priceCurrency": "USD", "price": 14}, '
               '"description": "Free and Pro plans", '
               '"name": "Pricing", '
               '"@context": "https://schema.org" }\n'
               'Free plan 100 requests per month')
        diff, truncated = check.exact_diff(old, new)
        self.assertIn('"price": 12', diff)
        self.assertIn('"price": 14', diff)
        self.assertFalse(truncated)

    def test_noise_classes_produce_no_diff(self):
        # Reordering / counters / copyright year: canonical diff is
        # empty, so no flag evidence is manufactured.
        old = ("Product features\nCustomer stories\nHelp center\n"
               "Company blog\nFree plan: 100 requests per month\n"
               "31,632 users joined in the last 7 days\n"
               "1,240,583 views\nRated 4.9 from 9,390 reviews\n"
               "© 2020-2026 Svc Inc. All rights reserved.")
        new = ("Company blog\nHelp center\nCustomer stories\n"
               "Product features\nFree plan: 100 requests per month\n"
               "29,201 users joined in the last 7 days\n"
               "1,298,110 views\nRated 5.0 from 9,397 reviews\n"
               "© 2020-2027 Svc Inc. All rights reserved.")
        diff, truncated = check.exact_diff(old, new)
        self.assertEqual(diff, "(no token diff after normalization)")
        self.assertFalse(truncated)

    def test_counter_shaped_limit_veto_intact_in_diff(self):
        # "100 users included" is a limit, not a counter: the number
        # must survive canonicalisation and appear literally.
        diff, truncated = check.exact_diff(
            "Free plan\n100 users included\n1000 views per month",
            "Free plan\n50 users included\n500 views per month")
        self.assertIn("- 100 users included", diff)
        self.assertIn("+ 50 users included", diff)
        self.assertIn("+ 500 views per month", diff)
        self.assertFalse(truncated)

    def test_long_inserted_line_price_at_end_visible(self):
        old = "Free plan 100 requests per month\nPro plan $12/month"
        long_line = (" ".join(["widget"] * 200)
                     + " Enterprise plan $99/month")
        new = old + "\n" + long_line
        diff, truncated = check.exact_diff(old, new)
        self.assertIn("$99/month", diff)
        # The rest of the giant inserted line was elided: partial
        # evidence, marked truncated so triage cannot dismiss on it.
        self.assertTrue(truncated)
        self.assertLessEqual(len(diff), 2000)

    def test_price_in_middle_of_giant_changed_span_visible(self):
        # Whole long line rewritten, price in the middle: head/tail
        # abbreviation must not elide exactly the price token.
        old = " ".join([f"alpha{i}" for i in range(150)]
                       + ["pro", "plan", "$12/month"]
                       + [f"omega{i}" for i in range(150)])
        new = " ".join([f"beta{i}" for i in range(150)]
                       + ["pro", "plan", "$14/month"]
                       + [f"gamma{i}" for i in range(150)])
        diff, truncated = check.exact_diff(old, new)
        self.assertIn("$12/month", diff)
        self.assertIn("$14/month", diff)
        self.assertTrue(truncated)
        self.assertLessEqual(len(diff), 2000)

    def test_complete_diff_not_marked_truncated(self):
        diff, truncated = check.exact_diff(
            "Free plan 100 requests per month",
            "Free plan 50 requests per month")
        self.assertEqual(
            diff,
            "- free plan 100 requests per month\n"
            "+ free plan 50 requests per month")
        self.assertFalse(truncated)

    def test_flag_excerpts_anchored_on_change_not_window(self):
        # Pricing filler before the price line used to fill the
        # 4,000-char excerpt window; an insertion at the top shifted
        # the price out of the new excerpt entirely.
        filler = [f"Plan feature {i}: pricing details and limits "
                  f"for every team size imaginable" for i in range(80)]
        old = "\n".join(filler + ["Pro plan $12/month"])
        new = "\n".join(["New banner: pricing update announcement"]
                        + filler + ["Pro plan $14/month"])
        old_excerpt, new_excerpt = check.flag_excerpts(old, new)
        self.assertIn("$12/month", old_excerpt)
        self.assertIn("$14/month", new_excerpt)
        self.assertLessEqual(len(old_excerpt), 4000)
        self.assertLessEqual(len(new_excerpt), 4000)
        # Changed lines first, not buried after the filler window.
        self.assertTrue(new_excerpt.startswith("pro plan $14/month")
                        or new_excerpt.startswith("new banner"))

    def test_flag_evidence_fields(self):
        evidence = check.flag_evidence(
            "Pro plan $12/month", "Pro plan $14/month")
        self.assertEqual(evidence["diff_format"],
                         "exact-canonical-v1")
        self.assertFalse(evidence["diff_truncated"])
        self.assertIn("$14/month", evidence["diff_snippet"])
        self.assertIn("$12/month", evidence["old_excerpt"])
        self.assertIn("$14/month", evidence["new_excerpt"])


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


class ReflagFlood20261219(unittest.TestCase):
    """Run 50535632085: flagged_today=234, pending=231, mostly the
    same formatting diffs re-flagging because stored snapshots could
    never compare equal to a fresh extraction. Fixtures are the real
    pending shapes for saner-ai and recall (compact glued JSON-LD,
    hidden FAQ text, "$48" vs "$ 48", breadcrumb position token)."""

    # Verbatim stored saner-ai JSON-LD line (compact, original order).
    SANER_OLD_LD = ('{"@context":"https://schema.org","@type":"WebPage",'
                    '"name":"Pricing","url":"https://www.saner.ai/pricing",'
                    '"description":"Compare the Free, Standard and Starter '
                    'plans for Saner.AI. Paid plans start at $8 per month '
                    'billed yearly."}')
    SANER_BODY = ("$ 0 /month\nLimited ~100 tasks & notes\n"
                  "Monthly price $ 12 $ 8 /month\nSave $ 48 billed yearly")

    def test_saner_compact_jsonld_canonical_equal(self):
        old = "Pricing | Saner.AI\n" + self.SANER_OLD_LD + "\n" + self.SANER_BODY
        new = check.extract_text(page(
            '{ "@context": "https://schema.org", "@type": "WebPage", '
            '"description": "Compare the Free, Standard and Starter '
            'plans for Saner.AI. Paid plans start at $8 per month '
            'billed yearly.", "name": "Pricing", '
            '"url": "https://www.saner.ai/pricing" }',
            body="Pricing | Saner.AI"))
        new += "\n" + self.SANER_BODY
        self.assertEqual(check.canonical_for_compare(old),
                         check.canonical_for_compare(new))

    def test_saner_hidden_faq_migration_not_vetoed_by_dollar_spacing(self):
        # Pre-v2 snapshot kept hidden FAQ text ("saves you $48");
        # fresh extraction drops it and shows "Save $ 48" visibly.
        # Same amount, different spacing: migration must absorb it.
        old = (self.SANER_OLD_LD + "\n" + self.SANER_BODY + "\n"
               "Saner.AI has three plans. Free costs $0. Starter is $8 "
               "a month and Standard is $16 a month, both billed yearly. "
               "Paid month to month, Starter is $12 and Standard is "
               "$20, so yearly billing saves you $48 a year on either "
               "plan. You can start on Free without a credit card.")
        new = (check.clean_jsonld(self.SANER_OLD_LD) + "\n"
               + self.SANER_BODY + "\nMonthly price $ 20 $ 16 /month\n"
               "Save $ 48 billed yearly")
        self.assertTrue(check.extractor_migration_unchanged(old, new))

    def test_saner_price_change_still_flags(self):
        old = self.SANER_OLD_LD + "\n" + self.SANER_BODY
        new = old.replace("$8 per month", "$9 per month") \
                 .replace("$ 12 $ 8 /month", "$ 12 $ 9 /month")
        self.assertNotEqual(check.canonical_for_compare(old),
                            check.canonical_for_compare(new))
        self.assertFalse(check.extractor_migration_unchanged(old, new))

    # Real recall shape: every JSON-LD block glued onto one compact
    # line in the stored snapshot (Organization with volatile logo,
    # FAQPage with prices, BreadcrumbList with position before name);
    # fresh extraction emits each block spaced, sorted, one per line.
    RECALL_OLD = (
        "Recall Pricing | Free, Plus from $10, Max from $38\n"
        '{"@context":"https://schema.org","@type":"Organization",'
        '"@id":"https://www.recall.it/#organization","name":"Recall",'
        '"url":"https://www.recall.it",'
        '"logo":"https://www.recall.it/icon.svg",'
        '"address":{"@type":"PostalAddress","addressLocality":"Amsterdam",'
        '"addressCountry":"NL"}}'
        '{"@context":"https://schema.org","@type":"FAQPage",'
        '"description":"Free: 10 AI summaries a month. Plus from '
        '$10/month. Max from $38/month."}'
        '{"@context":"https://schema.org","@type":"BreadcrumbList",'
        '"itemListElement":[{"@type":"ListItem","position":1,'
        '"name":"Home","item":"https://www.recall.it/"},'
        '{"@type":"ListItem","position":2,"name":"Pricing",'
        '"item":"https://www.recall.it/pricing"}]}\n'
        "Free\n10 AI summaries per month\nPlus\n$ 10\nper month")

    def recall_new(self, plus_price=10):
        blocks = [
            '{"@context": "https://schema.org", '
            '"@id": "https://www.recall.it/#organization", '
            '"@type": "Organization", "address": {"@type": '
            '"PostalAddress", "addressCountry": "NL", '
            '"addressLocality": "Amsterdam"}, "name": "Recall", '
            '"url": "https://www.recall.it"}',
            '{"@context": "https://schema.org", "@type": "FAQPage", '
            '"description": "Free: 10 AI summaries a month. Plus from '
            f'${plus_price}/month. Max from $38/month."}}',
            '{"@context": "https://schema.org", '
            '"@type": "BreadcrumbList", "itemListElement": '
            '[{"@type": "ListItem", "item": "https://www.recall.it/", '
            '"name": "Home", "position": 1}, {"@type": "ListItem", '
            '"item": "https://www.recall.it/pricing", '
            '"name": "Pricing", "position": 2}]}',
        ]
        return ("Recall Pricing | Free, Plus from $10, Max from $38\n"
                + "\n".join(blocks)
                + "\nFree\n10 AI summaries per month\nPlus\n$ 10\nper month")

    def test_recall_glued_jsonld_canonical_equal(self):
        self.assertEqual(check.canonical_for_compare(self.RECALL_OLD),
                         check.canonical_for_compare(self.recall_new()))
        self.assertTrue(check.extractor_migration_unchanged(
            self.RECALL_OLD, self.recall_new()))

    def test_recall_price_change_in_glued_jsonld_still_flags(self):
        new = self.recall_new(plus_price=12)
        self.assertNotEqual(check.canonical_for_compare(self.RECALL_OLD),
                            check.canonical_for_compare(new))
        self.assertFalse(check.extractor_migration_unchanged(
            self.RECALL_OLD, new))

    def test_embedded_and_trailing_jsonld(self):
        # Title-prefixed JSON (cohere shape) and JSON with trailing
        # visible text (modal shape) vs canonical separate lines.
        old = ('Different Types of API Keys | Cohere '
               '{"@context":"https://schema.org","@type":"BreadcrumbList",'
               '"name":"Pricing"}\nFree plan 100 requests')
        new = ('Different Types of API Keys | Cohere\n'
               '{"@context": "https://schema.org", '
               '"@type": "BreadcrumbList", "name": "Pricing"}\n'
               'Free plan 100 requests')
        self.assertEqual(check.canonical_for_compare(old),
                         check.canonical_for_compare(new))
        old2 = ('{"@context":"https://schema.org","@type":"Organization",'
                '"name":"Modal"} Pricing: Pay per second | Modal\n'
                'Free plan $30 included')
        new2 = ('{"@context": "https://schema.org", '
                '"@type": "Organization", "name": "Modal"}\n'
                'Pricing: Pay per second | Modal\nFree plan $30 included')
        self.assertEqual(check.canonical_for_compare(old2),
                         check.canonical_for_compare(new2))

    def test_copyright_line_absent_in_old_snapshot_no_flag(self):
        # Pre-v3 extraction dropped copyright lines whole; v3 keeps
        # the remainder. Canonical comparison must absorb that, but
        # a price sharing the legal line must still flag.
        old = "Free plan: 100 requests per month\nPro $12/month"
        new = old + "\n© Svc Inc. All rights reserved."
        self.assertEqual(check.canonical_for_compare(old),
                         check.canonical_for_compare(new))
        priced = old + "\n© Svc Inc. Pro $14/month"
        self.assertNotEqual(check.canonical_for_compare(old),
                            check.canonical_for_compare(priced))

    def test_legal_line_year_range_and_limited_company(self):
        # Real litmaps flag: year range after the company name and
        # "Limited" must not veto the pure-legal drop.
        old = "Free plan: 100 requests per month\nPro $12/month"
        new = old + "\nCopyright © Litmap Limited. 2016-2026. " \
                    "All rights reserved."
        self.assertEqual(check.canonical_for_compare(old),
                         check.canonical_for_compare(new))

    def test_embedded_jsonld_spaced_brace(self):
        # Real framer shape: title + '{ "@context": ...' on one line.
        old = ('Framer: Pricing { "@context": "https://schema.org", '
               '"@type": "Organization", "url": "https://www.framer.com" }\n'
               'Free plan 100 requests')
        new = ('Framer: Pricing\n'
               '{"@context": "https://schema.org", '
               '"@type": "Organization", "url": "https://www.framer.com"}\n'
               'Free plan 100 requests')
        self.assertEqual(check.canonical_for_compare(old),
                         check.canonical_for_compare(new))

    def test_truncation_at_line_boundary(self):
        html = "<body>" + "".join(
            f"<p>Free plan line {i} with 100 requests per month and "
            f"plenty of descriptive pricing text to fill space</p>"
            for i in range(2000)) + "</body>"
        text = check.extract_text(html)
        self.assertLessEqual(len(text), check.MAX_TEXT_CHARS)
        self.assertTrue(text.splitlines()[-1].endswith("fill space"))

    def test_ai_dismissed_hash_suppression_exact_text_only(self):
        # Gate 2026-12-20: only the exact page text Gemini dismissed
        # as proven noise is suppressed; any other hash re-flags.
        log = [
            {"action": "ai-dismissed-noise", "service_id": "a",
             "new_hash": "h1"},
            {"action": "ai-dismissed-noise", "service_id": "a",
             "new_hash": "h2"},
            {"action": "auto-dismissed-noise", "service_id": "b",
             "new_hash": "h3"},
            {"action": "manual-noise", "service_id": "c",
             "new_hash": "h4"},
            {"action": "ai-dismissed-noise", "service_id": "d"},
            "junk",
        ]
        dismissed = check.ai_dismissed_hashes(log)
        self.assertTrue(check.is_ai_dismissed(dismissed, "a", "h1"))
        self.assertTrue(check.is_ai_dismissed(dismissed, "a", "h2"))
        self.assertFalse(check.is_ai_dismissed(dismissed, "a", "hX"))
        # 2026-12-23 regrowth fix: rules/manual dismissals suppress
        # the exact judged text too, else they re-flag next day.
        self.assertTrue(check.is_ai_dismissed(dismissed, "b", "h3"))
        self.assertTrue(check.is_ai_dismissed(dismissed, "c", "h4"))
        self.assertFalse(check.is_ai_dismissed(dismissed, "b", "hX"))
        self.assertFalse(check.is_ai_dismissed(dismissed, "d", None))
        self.assertEqual(check.ai_dismissed_hashes(None), {})


class QueueRegrowth20261223(unittest.TestCase):
    """143 pending / 145 flagged / 6 auto-resolved: held snapshots
    re-flagged daily, truncated diffs were undismissable, rules
    dismissals re-flagged. Full-diff proof + auto-advance classes
    + repeat classification are the system fix."""

    def classify(self, old, new):
        return check.classify_change(
            check._canonical_lines(old), check._canonical_lines(new))

    def test_text_only_banner_is_proof_noise_not_price(self):
        cls, stats = self.classify(
            "introducing skills for sales teams\nfree plan 100 credits",
            "introducing ai roleplay for your team\nfree plan 100 credits")
        self.assertEqual(cls, "text-only")
        self.assertEqual(stats["price_units"], 0)

    def test_price_change_never_proof_noise(self):
        cls, _ = self.classify("pro $12/month", "pro $14/month")
        self.assertEqual(cls, "price")
        cls, _ = self.classify("100 users included", "50 users included")
        self.assertEqual(cls, "price")

    def test_counter_churn_is_volatile_auto_advance(self):
        # Canonical counter strip already eats "392 watching";
        # date-counter churn that survives canonicalisation is
        # volatile-class and auto-advances.
        cls, _ = self.classify("dec 22 incidents reported\nfree plan",
                               "dec 23 incidents reported\nfree plan")
        self.assertIn(cls, check.AUTO_ADVANCE_CLASSES)

    def test_jsonld_description_edit_not_text_only(self):
        cls, _ = self.classify(
            '{"@type": "offer", "description": "gpu sandboxes"}',
            '{"@type": "offer", "description": "cpu sandboxes"}')
        self.assertNotIn(cls, check.PROOF_NOISE_CLASSES)

    def test_flag_evidence_carries_proof_and_omitted_stats(self):
        ev = check.flag_evidence("hello world banner", "hello there banner")
        self.assertIn(ev["change_class"], check.PROOF_NOISE_CLASSES)
        self.assertFalse(ev["omitted_signal"])
        self.assertEqual(ev["omitted_units"], 0)

    def test_truncated_diff_omitted_signal_flag(self):
        # Many text units + one price unit: price renders first, so
        # omitted remainder is signal-free.
        old = "\n".join([f"marketing line number {i} here"
                         for i in range(140)] + ["pro $12/month"])
        new = "\n".join([f"marketing copy variant {i} here"
                         for i in range(140)] + ["pro $14/month"])
        ev = check.flag_evidence(old, new)
        self.assertTrue(ev["diff_truncated"])
        self.assertIn("$14/month", ev["diff_snippet"])
        self.assertEqual(ev["change_class"], "price")

    def test_queue_flag_repeat_classification(self):
        pending = []
        e1 = {"service_id": "a", "new_hash": "h1", "date": "2026-12-21"}
        self.assertEqual(check.queue_flag(pending, e1, "2026-12-21"),
                         "new")
        e2 = {"service_id": "a", "new_hash": "h1", "date": "2026-12-22"}
        self.assertEqual(check.queue_flag(pending, e2, "2026-12-22"),
                         "repeat_same")
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["last_seen"], "2026-12-22")
        e3 = {"service_id": "a", "new_hash": "h2", "date": "2026-12-23"}
        self.assertEqual(check.queue_flag(pending, e3, "2026-12-23"),
                         "repeat_changed")
        self.assertEqual(e3["first_flagged"], "2026-12-21")
        self.assertGreaterEqual(e3["reflags"], 2)


class Audit20261224(unittest.TestCase):
    """Bot-queue audit fixes A1/A2/A3/A4/A5/A6/A7/B1/C1/C2."""

    def classify(self, old, new):
        return check.classify_change(
            check._canonical_lines(old), check._canonical_lines(new))[0]

    def test_a1_shutdown_never_proof_noise(self):
        self.assertNotIn(self.classify(
            "acme is shutting down soon", "acme is shutting down now"),
            check.PROOF_NOISE_CLASSES)
        self.assertNotIn(self.classify(
            "welcome to acme\nexport your data anytime",
            "acme is shutting down\nexport your data anytime"),
            check.PROOF_NOISE_CLASSES)
        self.assertNotIn(self.classify(
            "feature available for everyone",
            "feature removed for everyone"),
            check.PROOF_NOISE_CLASSES)

    def test_a3_deadline_dates_not_canonicalised_away(self):
        self.assertNotEqual(
            check.canonical_for_compare("free plan ends 2026-12-31"),
            check.canonical_for_compare("free plan ends 2027-06-30"))
        # Non-deadline date churn still strips.
        self.assertEqual(
            check.canonical_for_compare("updated 2026-01-01 blog post"),
            check.canonical_for_compare("updated 2026-12-01 blog post"))

    def test_a3_bare_user_limit_not_stripped_or_volatile(self):
        self.assertNotEqual(check.canonical_for_compare("100 users"),
                            check.canonical_for_compare("50 users"))
        self.assertEqual(self.classify("100 users", "50 users"), "digit")
        # Large formatted counter still canonicalises away.
        self.assertEqual(
            check.canonical_for_compare("1,240,583 views"),
            check.canonical_for_compare("1,298,110 views"))

    def test_a7_volatile_needs_counter_context_per_unit(self):
        cls, _ = check.classify_change(
            ["100", "31,632 users joined"],
            ["50", "31,700 users joined"])
        self.assertEqual(cls, "digit")
        cls, _ = check.classify_change(
            ["31,632 users joined"], ["31,700 users joined"])
        self.assertEqual(cls, "volatile")

    def test_a4_binary_and_gzip_bodies(self):
        from email.message import Message
        garbage = "x" * 300 + "\x01\x02\x03" * 50
        self.assertIsNotNone(check.rejection_reason(garbage))
        h = Message(); h["Content-Type"] = "text/html; charset=utf-8"
        h["Content-Encoding"] = "gzip"
        self.assertEqual(
            check._decode_body(gzip.compress(b"<p>Free plan</p>"), h),
            "<p>Free plan</p>")
        h2 = Message(); h2["Content-Type"] = "application/octet-stream"
        with self.assertRaises(ValueError):
            check._decode_body(b"\x00\x01\x02" * 100, h2)
        h3 = Message(); h3["Content-Type"] = "text/html"
        with self.assertRaises(ValueError):
            check._decode_body(bytes(range(256)) * 4, h3)

    def test_a2_pruned_hash_never_suppressed(self):
        log = [{"action": "queue-pruned", "service_id": "a",
                "new_hash": "h1",
                "reason": "superseded duplicate or expired flag"},
               {"action": "auto-dismissed-noise", "service_id": "b",
                "new_hash": "h2",
                "reason": "superseded duplicate or expired flag"}]
        dismissed = check.proven_noise_hashes(log)
        self.assertFalse(check.is_ai_dismissed(dismissed, "a", "h1"))
        self.assertFalse(check.is_ai_dismissed(dismissed, "b", "h2"))

    def test_c1_repeat_same_expires_from_last_seen(self):
        pending = [{"service_id": "a", "date": "2026-11-01",
                    "last_seen": "2026-12-23", "new_hash": "h1",
                    "diff_snippet": "- x\n+ y"}]
        kept, stats = check.prune_pending(pending, date(2026, 12, 24))
        self.assertEqual(len(kept), 1)
        self.assertEqual(stats["expired"], 0)
        pending[0]["last_seen"] = "2026-11-20"
        kept, stats = check.prune_pending(pending, date(2026, 12, 24))
        self.assertEqual(len(kept), 0)
        self.assertEqual(stats["expired"], 1)

    def test_b1_c2_heartbeat_cross_checks(self):
        status = {"pending_total": 1, "pending_after_triage": 1,
                  "ai_label_status": "ok"}
        labels = {"generated_at": "2026-12-24T07:00:00+00:00",
                  "status": "ok", "labels": []}
        errors, _ = check.heartbeat_problems(
            status, [{"service_id": "a"}], labels, "2026-12-24",
            triage_log=[])
        self.assertEqual(errors, [])
        # Stale ai-labels (killed Gemini step) fails visibly.
        stale = dict(labels, generated_at="2026-12-23T07:00:00+00:00")
        errors, _ = check.heartbeat_problems(
            status, [{"service_id": "a"}], stale, "2026-12-24")
        self.assertTrue(any("stale" in e for e in errors))
        # Missing ai status / labels fails, never green silence.
        errors, _ = check.heartbeat_problems(
            {"pending_total": 0}, [], None, "2026-12-24")
        self.assertGreaterEqual(len(errors), 2)
        # Queue count mismatch fails.
        errors, _ = check.heartbeat_problems(
            status, [], labels, "2026-12-24")
        self.assertTrue(any("pending" in e for e in errors))

    def test_a5_a6_c2_visibility_helpers(self):
        self.assertTrue(check.is_capped_text(
            "x" * check.MAX_TEXT_CHARS))
        self.assertFalse(check.is_capped_text("short page"))
        entry = check.rebaseline_log_entry(
            "2026-12-24", "a", "A", "primary", "target switched", "h9")
        self.assertNotIn(entry["action"], check.PROVEN_NOISE_ACTIONS)
        self.assertFalse(check.is_ai_dismissed(
            check.proven_noise_hashes([entry]), "a", "h9"))
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "triage-log.json"
            path.write_text("{corrupt", encoding="utf-8")
            self.assertEqual(
                check.load_triage_log_for_append(path, "2026-12-24"),
                [])
            self.assertTrue(
                (Path(td) / "triage-log.corrupt-2026-12-24.json")
                .exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
