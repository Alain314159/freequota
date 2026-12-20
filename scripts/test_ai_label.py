#!/usr/bin/env python3
"""Unit tests for scripts/ai_label.py (no network, fake transport)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_label  # noqa: E402
import check  # noqa: E402


def flag(sid, diff="- pro $12\n+ pro $14", exact=True, priority="10",
         truncated=False):
    f = {"service_id": sid, "service": sid, "date": "2026-12-20",
         "check_kind": "primary", "diff_snippet": diff,
         "priority": priority, "new_hash": f"hash-{sid}",
         "old_excerpt": "old", "new_excerpt": "new"}
    if exact:
        f["diff_format"] = check.DIFF_FORMAT
        f["diff_truncated"] = truncated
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


class DiscardGuards(unittest.TestCase):
    """Gate 2026-12-20: only probable-noise + complete exact
    readable diff may be dismissed. Truncated diffs labelled noise
    by Gemini (3 in the gate sample) must stay queued."""

    def rows(self, *pairs):
        return [{"service_id": sid, "ai_label": label,
                 "reason": "r", "priority": 0}
                for sid, label in pairs]

    def test_only_proven_noise_dismissed_and_logged(self):
        flags = [flag("noise"), flag("real"), flag("unc"),
                 flag("trunc", truncated=True),
                 flag("legacy", exact=False),
                 flag("binary", diff="- \x03\x00garbage\n+ \x04\x00junk")]
        rows = self.rows(("noise", "probable-noise"),
                         ("real", "probable-real"),
                         ("unc", "uncertain"),
                         ("trunc", "probable-noise"),
                         ("legacy", "probable-noise"),
                         ("binary", "probable-noise"))
        kept, log, rows = ai_label.apply_labels(
            flags, rows, "2026-12-20", "gemini-2.5-flash")
        self.assertEqual([f["service_id"] for f in kept],
                         ["real", "unc", "trunc", "legacy", "binary"])
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["action"], "ai-dismissed-noise")
        self.assertEqual(log[0]["service_id"], "noise")
        self.assertEqual(log[0]["new_hash"], "hash-noise")
        self.assertEqual(log[0]["model"], "gemini-2.5-flash")
        discarded = {r["service_id"]: r["discarded"] for r in rows}
        self.assertTrue(discarded["noise"])
        self.assertFalse(any(v for k, v in discarded.items()
                             if k != "noise"))

    def test_missing_truncated_field_never_dismissed(self):
        f = flag("x")
        del f["diff_truncated"]
        self.assertFalse(ai_label.discardable(f, "probable-noise"))


if __name__ == "__main__":
    unittest.main()
