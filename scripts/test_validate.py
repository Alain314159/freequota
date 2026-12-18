#!/usr/bin/env python3
"""Unit tests for the schema checks added in the 2026-12-18 audit.

Run: python3 -m unittest scripts.test_validate  (from repo root)
 or: python3 scripts/test_validate.py
"""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import load_services, validate  # noqa: E402

BASE = {
    "id": "example-api",
    "name": "Example API",
    "category": "llm-api",
    "tagline": "Example models with a free developer tier",
    "free_tier": "1,000 requests/day on the free plan",
    "card_required": False,
    "expires": "never",
    "url": "https://example.com/pricing",
    "source_url": "https://example.com/pricing",
    "verified_at": "2026-12-17",
    "has_free_tier": True,
    "access_type": "api",
    "paid_from": "$10/month",
    "use_cases": ["chat", "code"],
    "specialty": "generalist",
}


def entry(**overrides):
    e = copy.deepcopy(BASE)
    e.update(overrides)
    return e


class ValidateTest(unittest.TestCase):
    def errors(self, services):
        return validate(services)[0]

    def test_base_entry_is_clean(self):
        errors, _ = validate([entry()])
        self.assertEqual(errors, [])

    def test_unknown_category_is_error(self):
        self.assertTrue(any("category" in e for e in
                            self.errors([entry(category="llm-apis")])))

    def test_unknown_use_case_is_error(self):
        self.assertTrue(any("use_cases" in e for e in
                            self.errors([entry(use_cases=["chatting"])])))

    def test_strict_slug_rejects_double_hyphen(self):
        self.assertTrue(self.errors([entry(id="example--api")]))

    def test_duplicate_normalised_name_is_error(self):
        other = entry(id="example-api-2", name="example  api!")
        self.assertTrue(any("duplicate normalised name" in e for e in
                            self.errors([entry(), other])))

    def test_trial_only_with_free_tier_is_error(self):
        self.assertTrue(any("expires" in e for e in
                            self.errors([entry(expires="trial 14 days")])))

    def test_never_without_free_tier_is_error(self):
        self.assertTrue(any("expires" in e for e in
                            self.errors([entry(has_free_tier=False)])))

    def test_no_free_tier_text_with_free_flag_is_error(self):
        self.assertTrue(self.errors([entry(free_tier="No free tier. Trial only.")]))

    def test_benchmark_without_source_is_error(self):
        self.assertTrue(any("benchmark" in e for e in
                            self.errors([entry(benchmark="Score 50 (2026)")])))
        self.assertTrue(any("orphan" in e for e in self.errors(
            [entry(benchmark_source_url="https://example.com/bench")])))

    def test_future_verified_at_is_error(self):
        self.assertTrue(any("verified_at" in e for e in
                            self.errors([entry(verified_at="2999-01-01")])))

    def test_placeholder_not_stated_is_error(self):
        self.assertTrue(self.errors([entry(paid_from="not stated")]))

    def test_dead_risk_is_warning_not_error(self):
        errors, warnings = validate([entry(notes="Service shut down in 2026.")])
        self.assertEqual(errors, [])
        self.assertTrue(any("dead-service risk" in w for w in warnings))

    def test_explicit_null_split_from_missing_in_warnings(self):
        _, warnings = validate([entry(free_models=None)])
        line = next(w for w in warnings if w.startswith("null/missing: free_models"))
        self.assertIn("explicit null=1", line)

    def test_duplicate_json_key_rejected(self):
        path = Path(__file__).parent / "_dup_key_fixture.json"
        try:
            path.write_text('[{"id": "a", "id": "b"}]')
            with self.assertRaises(ValueError):
                load_services(path)
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
