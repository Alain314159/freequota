#!/usr/bin/env python3
"""Unit tests for scripts/ai_label.py (no network, fake transport)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_label  # noqa: E402
import check  # noqa: E402


def flag(sid, diff="- pro $12\n+ pro $14", exact=True, priority="10"):
    f = {"service_id": sid, "diff_snippet": diff, "priority": priority}
    if exact:
        f["diff_format"] = check.DIFF_FORMAT
    return f


class LabelFlags(unittest.TestCase):
    def test_labels_sorted_real_first(self):
        def transport(prompt):
            return json.dumps([
                {"id": "a", "label": "probable-noise", "reason": "x"},
                {"id": "b", "label": "probable-real", "reason": "y"}])
        rows = ai_label.label_flags([flag("a"), flag("b")], transport)
        self.assertEqual([r["service_id"] for r in rows], ["b", "a"])

    def test_legacy_diff_never_sent(self):
        def transport(prompt):
            raise AssertionError("legacy diff must not reach the AI")
        rows = ai_label.label_flags([flag("old", exact=False)], transport)
        self.assertEqual(rows[0]["ai_label"], "uncertain")

    def test_prompt_carries_hard_rules(self):
        import ai_backtest
        prompt = ai_backtest.build_prompt(
            [{"service_id": "a", "diff_snippet": "- x\n+ y"}])
        self.assertIn("Symmetric swap = noise", prompt)
        self.assertIn("NEVER", prompt)
        self.assertIn("free trial usage", prompt)


if __name__ == "__main__":
    unittest.main()
