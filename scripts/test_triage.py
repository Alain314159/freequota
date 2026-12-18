#!/usr/bin/env python3
"""Unit tests for scripts/triage.py (stdlib unittest, no network).

Run: python3 scripts/test_triage.py
"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
        e = entry(diff_snippet="(no line diff after normalization)")
        noise, _ = triage.classify(e)
        self.assertTrue(noise)


class TriageQueue(unittest.TestCase):
    def test_dismisses_only_noise_and_logs(self):
        pending = [
            entry(service_id="noise",
                  diff_snippet="(no line diff after normalization)"),
            entry(service_id="real", diff_snippet="-$12/month\n+$10/month",
                  old_excerpt="$12/month", new_excerpt="$10/month"),
            entry(service_id="real", date="2026-12-17",
                  diff_snippet="-$15/month\n+$12/month",
                  old_excerpt="$15/month", new_excerpt="$12/month"),
        ]
        kept, log = triage.triage(pending, TODAY)
        self.assertEqual([e["service_id"] for e in kept], ["real"])
        self.assertEqual(len(log), 2)  # noise + superseded duplicate
        self.assertTrue(all(e["action"] == "auto-dismissed-noise"
                            for e in log))


if __name__ == "__main__":
    unittest.main(verbosity=2)
