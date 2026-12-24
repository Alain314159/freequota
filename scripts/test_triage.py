#!/usr/bin/env python3
"""Unit tests for scripts/triage.py (stdlib unittest, no network).

Run: python3 scripts/test_triage.py
"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
import triage  # noqa: E402

TODAY = date(2026, 12, 18)


def entry(**kw):
    base = {"service_id": "svc", "service": "Svc", "date": "2026-12-18",
            "check_kind": "primary", "new_hash": "abc",
            "old_excerpt": "Free plan 100 requests",
            "new_excerpt": "Free plan 100 requests",
            "diff_snippet": ""}
    base.update(kw)
    return base


class Classify(unittest.TestCase):
    def test_volatile_only_diff_is_noise(self):
        e = entry(diff_snippet=(
            '-{"reviewCount": 9390, "offers": {"price": 10}}\n'
            '+{"reviewCount": 9397, "offers": {"price": 10}}'))
        noise, _ = triage.classify(e)
        self.assertTrue(noise)

    def test_price_change_never_noise_even_if_excerpt_matches(self):
        # The Metricool case: truncated excerpt identical, diff shows
        # a real price move. Must keep.
        e = entry(diff_snippet="-$12/month\n+$10/month")
        noise, _ = triage.classify(e)
        self.assertFalse(noise)

    def test_credit_number_change_never_noise(self):
        e = entry(diff_snippet="-100 credits per month\n+50 credits per month",
                  old_excerpt="100 credits", new_excerpt="50 credits")
        noise, _ = triage.classify(e)
        self.assertFalse(noise)

    def test_truncated_diff_proves_nothing(self):
        e = entry(diff_snippet="-" + "x" * 1999)
        noise, reason = triage.classify(e)
        self.assertFalse(noise)
        self.assertIn("truncated", reason)

    def test_no_baseline_excerpt_kept(self):
        noise, _ = triage.classify(entry(old_excerpt=""))
        self.assertFalse(noise)

    def test_counter_churn_is_noise(self):
        e = entry(diff_snippet=(
            "-31632 users joined in the last 7 days\n"
            "+29201 users joined in the last 7 days"))
        noise, _ = triage.classify(e)
        self.assertTrue(noise)

    def test_no_line_diff_is_noise(self):
        e = entry(diff_snippet="(no line diff after normalization)",
                  diff_truncated=False)
        noise, _ = triage.classify(e)
        self.assertTrue(noise)

    def test_exact_diff_truncated_flag_proves_nothing(self):
        # Short but explicitly incomplete exact diff: the omitted
        # changes could hide a price move, so never auto-dismiss.
        e = entry(diff_snippet="-31632 users joined\n+29201 users joined",
                  diff_format="exact-canonical-v1", diff_truncated=True)
        noise, reason = triage.classify(e)
        self.assertFalse(noise)
        self.assertIn("truncated", reason)

    def test_exact_complete_diff_at_cap_can_prove_noise(self):
        # Explicit completeness beats the legacy length heuristic:
        # a complete exact diff at/over 2000 chars is full evidence.
        pad = " ".join(["widget"] * 400)
        e = entry(diff_snippet=f"-{pad} 31632 users joined\n"
                               f"+{pad} 29201 users joined",
                  diff_format="exact-canonical-v1", diff_truncated=False)
        self.assertGreaterEqual(len(e["diff_snippet"]), 2000)
        noise, _ = triage.classify(e)
        self.assertTrue(noise)

    def test_legacy_queue_entry_without_flags_unchanged(self):
        # Existing pending entries (no diff_format/diff_truncated)
        # keep the old heuristics exactly.
        e = entry(diff_snippet="-" + "x" * 1999)
        self.assertNotIn("diff_truncated", e)
        noise, _ = triage.classify(e)
        self.assertFalse(noise)

    def test_exact_diff_from_check_keeps_real_price(self):
        # End to end: insertion at the top + price change at the
        # bottom; the stored exact diff must keep the flag.
        filler = [f"Widget feature description {i} in detail"
                  for i in range(80)]
        old = "\n".join(filler + ["Pro plan $12/month"])
        new = "\n".join([f"Promo announcement {i} in detail"
                         for i in range(80)]
                        + filler + ["Pro plan $14/month"])
        evidence = check.flag_evidence(old, new)
        e = entry(**evidence)
        noise, _ = triage.classify(e)
        self.assertFalse(noise)
        self.assertIn("$14/month", e["diff_snippet"])

    def test_exact_diff_from_check_dismisses_proven_noise(self):
        evidence = check.flag_evidence(
            "Free plan 100 requests\n31,632 users joined in the "
            "last 7 days\n© 2026 Svc Inc",
            "Free plan 100 requests\n29,201 users joined in the "
            "last 7 days\n© 2027 Svc Inc")
        noise, _ = triage.classify(entry(**evidence))
        self.assertTrue(noise)


class TriageQueue(unittest.TestCase):
    def test_dismisses_only_noise_and_logs(self):
        pending = [
            entry(service_id="noise",
                  diff_snippet="(no line diff after normalization)",
                  diff_truncated=False),
            entry(service_id="real", diff_snippet="-$12/month\n+$10/month",
                  old_excerpt="$12/month", new_excerpt="$10/month"),
            entry(service_id="real", date="2026-12-17",
                  diff_snippet="-$15/month\n+$12/month",
                  old_excerpt="$15/month", new_excerpt="$12/month"),
        ]
        kept, log = triage.triage(pending, TODAY)
        self.assertEqual([e["service_id"] for e in kept], ["real"])
        self.assertEqual(len(log), 2)  # noise + superseded duplicate
        # Audit A2: the superseded duplicate is queue-pruned
        # (unreviewed), never proven noise.
        actions = {e["service_id"]: e["action"] for e in log}
        self.assertEqual(actions["noise"], "auto-dismissed-noise")
        self.assertEqual(actions["real"], "queue-pruned")


class BotRegressionNoiseAutoDiscard(unittest.TestCase):
    """191-flag triage (93d340f): proven noise classes must classify
    as auto-discardable, with the diff itself as evidence."""

    def assert_noise(self, **kw):
        noise, reason = triage.classify(entry(**kw))
        self.assertTrue(noise, reason)

    def test_jsonld_key_reordering(self):
        self.assert_noise(diff_snippet=(
            '-{"@context":"https://schema.org","name":"Pricing",'
            '"description":"Free and Pro plans start at $12"}\n'
            '+{"@context": "https://schema.org", '
            '"description": "Free and Pro plans start at $12", '
            '"name": "Pricing"}'))

    def test_jsonld_whitespace_indentation(self):
        self.assert_noise(diff_snippet=(
            '-{"name":"Svc","offers":{"price":12}}\n'
            '+{ "name": "Svc", "offers": { "price": 12 } }'))

    def test_excerpt_truncation_shift_same_content(self):
        # Excerpts truncated at different points by the JSON-LD
        # reformat; the stored diff proves identical content.
        self.assert_noise(
            old_excerpt='{"name":"Pricing","description":"Free plan $12',
            new_excerpt='{ "description": "Free plan $12", "name": "Pric',
            diff_snippet=(
                '-{"name":"Pricing","description":"Free plan details"}\n'
                '+{ "description": "Free plan details", '
                '"name": "Pricing" }'))

    def test_menu_line_reordering(self):
        self.assert_noise(diff_snippet=(
            "-Product features Customer stories Help center Company blog\n"
            "+Company blog Help center Customer stories Product features"))

    def test_whitespace_only_diff(self):
        self.assert_noise(diff_snippet=(
            "-Free plan:   100   requests per month\n"
            "+Free plan: 100 requests per month"))

    def test_user_counter_churn(self):
        self.assert_noise(diff_snippet=(
            "-31632 users joined in the last 7 days\n"
            "+29201 users joined in the last 7 days"))

    def test_view_counter_churn(self):
        self.assert_noise(diff_snippet="-1240583 views\n+1298110 views")

    def test_rating_counter_churn(self):
        self.assert_noise(diff_snippet=(
            "-Rated 4.9 from 9390 reviews\n"
            "+Rated 5.0 from 9397 reviews"))

    def test_date_churn(self):
        self.assert_noise(diff_snippet=(
            "-Last updated December 18, 2026\n"
            "+Last updated December 19, 2026"))

    def test_copyright_year_change(self):
        self.assert_noise(diff_snippet=(
            "-© 2026 Svc Inc. All rights reserved.\n"
            "+© 2027 Svc Inc. All rights reserved."))

    def test_copyright_year_range_change(self):
        self.assert_noise(diff_snippet=(
            "-© 2020-2026 Svc Inc\n+© 2020-2027 Svc Inc"))


class BotRegressionRealNeverDiscard(unittest.TestCase):
    """Real-change classes: classify must keep, however small the
    diff or however much proven noise surrounds it."""

    def assert_kept(self, **kw):
        noise, reason = triage.classify(entry(**kw))
        self.assertFalse(noise, reason)

    def test_price_change_12_to_14(self):
        self.assert_kept(diff_snippet="-$12/month\n+$14/month",
                         old_excerpt="$12/month", new_excerpt="$14/month")

    def test_free_limit_minutes_5_to_3(self):
        self.assert_kept(
            diff_snippet=("-Free plan includes 5 minutes of video "
                          "per month\n"
                          "+Free plan includes 3 minutes of video "
                          "per month"),
            old_excerpt="5 minutes free", new_excerpt="3 minutes free")

    def test_free_limit_credits_1000_to_500(self):
        self.assert_kept(diff_snippet=("-1000 credits per month\n"
                                       "+500 credits per month"),
                         old_excerpt="1000 credits",
                         new_excerpt="500 credits")

    def test_free_tier_removed(self):
        self.assert_kept(
            diff_snippet=("-Free plan $0 forever\n"
                          "+Pro plan only, starting at $12/month"),
            old_excerpt="Free plan $0", new_excerpt="Pro $12/month")

    def test_card_required_wording_change(self):
        self.assert_kept(
            diff_snippet=("-Free plan. No credit card required.\n"
                          "+Free plan. Credit card required."),
            old_excerpt="No credit card required",
            new_excerpt="Credit card required")

    def test_quota_number_change(self):
        self.assert_kept(
            diff_snippet=("-Free quota: 10000 requests per month\n"
                          "+Free quota: 5000 requests per month"),
            old_excerpt="quota 10000 requests",
            new_excerpt="quota 5000 requests")

    def test_price_change_hidden_by_jsonld_reorder(self):
        # Noise-shaped diff (reorder + spacing) carrying a real price
        # move: never auto-discard.
        self.assert_kept(diff_snippet=(
            '-{"name":"Pricing","offers":{"price":12}}\n'
            '+{ "offers": {"price": 14}, "name": "Pricing" }'))

    def test_counter_churn_plus_limit_change(self):
        self.assert_kept(
            diff_snippet=("-9390 reviews, free limit 100 requests\n"
                          "+9397 reviews, free limit 50 requests"),
            old_excerpt="limit 100 requests",
            new_excerpt="limit 50 requests")

    def test_menu_reorder_with_limit_values_kept(self):
        # Identical token multiset, but the values swapped plans:
        # reorder dismissal is vetoed by limit language/digits.
        self.assert_kept(diff_snippet=(
            "-Free 100 requests Pro 1000 requests\n"
            "+Free 1000 requests Pro 100 requests"))

    def test_users_included_limit_kept(self):
        self.assert_kept(diff_snippet=("-100 users included\n"
                                       "+50 users included"),
                         old_excerpt="100 users included",
                         new_excerpt="50 users included")

    def test_views_included_limit_kept(self):
        self.assert_kept(diff_snippet=("-1000 views included\n"
                                       "+500 views included"),
                         old_excerpt="1000 views included",
                         new_excerpt="500 views included")

    def test_copyright_range_plus_price_kept(self):
        self.assert_kept(diff_snippet=(
            "-© 2020-2026 Svc Inc. Pro $12/month\n"
            "+© 2020-2027 Svc Inc. Pro $14/month"))

    def test_bare_number_change_kept(self):
        # No counter/date context in the diff: proves nothing.
        self.assert_kept(diff_snippet="-100\n+50",
                         old_excerpt="100", new_excerpt="50")

    def test_mixed_queue_dismisses_noise_keeps_real(self):
        pending = [
            entry(service_id="noise-ld", diff_snippet=(
                '-{"name":"Pricing","description":"Free plans $12"}\n'
                '+{ "description": "Free plans $12", "name": "Pricing" }')),
            entry(service_id="noise-counter", diff_snippet=(
                "-31632 users joined in the last 7 days\n"
                "+29201 users joined in the last 7 days")),
            entry(service_id="real-price",
                  diff_snippet="-$12/month\n+$14/month",
                  old_excerpt="$12/month", new_excerpt="$14/month"),
            entry(service_id="real-limit",
                  diff_snippet=("-1000 credits per month\n"
                                "+500 credits per month"),
                  old_excerpt="1000 credits", new_excerpt="500 credits"),
        ]
        kept, log = triage.triage(pending, TODAY)
        self.assertEqual({e["service_id"] for e in kept},
                         {"real-price", "real-limit"})
        self.assertEqual({e["service_id"] for e in log},
                         {"noise-ld", "noise-counter"})
        self.assertTrue(all(e["action"] == "auto-dismissed-noise"
                            and e["reason"] for e in log))


class FullDiffProof20261223(unittest.TestCase):
    """Truncated snippets deadlocked dismissal; the stored
    change_class proof (full diff, pre-cap) must dismiss."""

    def test_truncated_text_only_proof_dismissed(self):
        e = entry(diff_snippet="- banner one\n+ banner two\n"
                               "… (more changes truncated)",
                  diff_format=check.DIFF_FORMAT,
                  diff_truncated=True, change_class="text-only",
                  changed_units=40, price_units=0, digit_units=0,
                  text_units=40)
        is_noise, reason = triage.classify(e)
        self.assertTrue(is_noise, reason)

    def test_inconsistent_proof_kept(self):
        e = entry(diff_snippet="- pro $12\n+ pro $14",
                  diff_format=check.DIFF_FORMAT,
                  diff_truncated=False, change_class="text-only",
                  changed_units=1, price_units=1, digit_units=0,
                  text_units=0)
        is_noise, _ = triage.classify(e)
        self.assertFalse(is_noise)

    def test_price_class_kept(self):
        e = entry(diff_snippet="- pro $12\n+ pro $14",
                  diff_truncated=False, change_class="price",
                  changed_units=1, price_units=1, digit_units=0)
        self.assertFalse(triage.classify(e)[0])


class Audit20261224(unittest.TestCase):
    """A1 shutdown veto, A2 queue-pruned, A3 bare limit, A8 proof."""

    def test_a2_expired_flag_logged_queue_pruned_not_noise(self):
        pending = [entry(service_id="old", date="2026-11-01",
                         new_hash="h-old")]
        kept, log = triage.triage(pending, date(2026, 12, 24))
        self.assertEqual(kept, [])
        self.assertEqual(log[0]["action"], "queue-pruned")
        dismissed = check.proven_noise_hashes(log)
        self.assertFalse(check.is_ai_dismissed(dismissed, "old", "h-old"))

    def test_a1_shutdown_proof_kept(self):
        e = entry(diff_snippet="- welcome to acme\n"
                               "+ acme is shutting down, export your data",
                  diff_format=check.DIFF_FORMAT, diff_truncated=False,
                  change_class="text-only", changed_units=1,
                  price_units=0, digit_units=0, text_units=1)
        self.assertFalse(triage.classify(e)[0])

    def test_a8_proof_missing_stats_kept(self):
        e = entry(diff_snippet="- banner one\n+ banner two",
                  change_class="text-only")
        self.assertFalse(triage.classify(e)[0])
        e = entry(diff_snippet="- banner one\n+ banner two",
                  diff_format=check.DIFF_FORMAT, diff_truncated=False,
                  change_class="text-only", changed_units=5,
                  price_units=0, digit_units=0, text_units=1)
        self.assertFalse(triage.classify(e)[0])

    def test_a8_no_diff_truncated_or_unknown_kept(self):
        for kw in ({"diff_truncated": True}, {}):
            e = entry(diff_snippet="(no line diff after normalization)",
                      **kw)
            self.assertFalse(triage.classify(e)[0], kw)

    def test_a3_bare_user_limit_kept(self):
        e = entry(diff_snippet="-100 users\n+50 users",
                  old_excerpt="100 users", new_excerpt="50 users")
        self.assertFalse(triage.classify(e)[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
