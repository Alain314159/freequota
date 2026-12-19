#!/usr/bin/env python3
"""Unit tests for scripts/ai_backtest.py (no network, fake transport).

Run: python3 scripts/test_ai_backtest.py
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_backtest  # noqa: E402
import check  # noqa: E402


def item(sid, label, diff="- pro plan $12/month\n+ pro plan $14/month"):
    return {"service_id": sid, "label": label, "diff_snippet": diff,
            "diff_format": check.DIFF_FORMAT}


class Gate(unittest.TestCase):
    def test_gate_passes_when_no_real_is_noise(self):
        items = [item("a", "real"), item("b", "noise"),
                 item("c", "uncertain")]
        result = ai_backtest.evaluate(items, {
            "a": "probable-real", "b": "probable-noise",
            "c": "uncertain"})
        self.assertTrue(result["gate_passed"])
        self.assertEqual(result["real_as_noise"], [])

    def test_gate_fails_on_one_real_as_noise(self):
        # The historical failure: 7/11 and 6/11. One is enough.
        items = [item("a", "real"), item("b", "real")]
        result = ai_backtest.evaluate(items, {
            "a": "probable-real", "b": "probable-noise"})
        self.assertFalse(result["gate_passed"])
        self.assertEqual(result["real_as_noise"], ["b"])

    def test_gate_fails_on_unlabelled_real(self):
        result = ai_backtest.evaluate([item("a", "real")], {})
        self.assertFalse(result["gate_passed"])
        self.assertEqual(result["real_unlabelled"], ["a"])

    def test_uncertain_real_does_not_fail_gate(self):
        result = ai_backtest.evaluate(
            [item("a", "real")], {"a": "uncertain"})
        self.assertTrue(result["gate_passed"])


class PromptAndParsing(unittest.TestCase):
    def test_prompt_has_examples_and_diffs(self):
        prompt = ai_backtest.build_prompt([item("svc-a", "real")])
        self.assertIn("100 users included", prompt)
        self.assertIn("more changes truncated", prompt)
        self.assertIn("### id: svc-a", prompt)
        self.assertIn("$14/month", prompt)

    def test_parse_reply_and_missing_label_rejected(self):
        batch = [item("a", "real"), item("b", "noise")]
        parsed = ai_backtest.parse_ai_reply(
            '[{"id":"a","label":"probable-real","reason":"price"},'
            '{"id":"b","label":"probable-noise","reason":"counter"}]',
            batch)
        self.assertEqual(parsed["a"][0], "probable-real")
        with self.assertRaises(ValueError):
            ai_backtest.parse_ai_reply(
                '[{"id":"a","label":"probable-real"}]', batch)
        with self.assertRaises(ValueError):
            ai_backtest.parse_ai_reply("not json", batch)
        with self.assertRaises(ValueError):
            ai_backtest.parse_ai_reply(
                '[{"id":"a","label":"noise"},'
                '{"id":"b","label":"probable-noise"}]', batch)

    def test_run_backtest_batches_with_fake_transport(self):
        items = [item(f"svc-{i}", "real" if i == 0 else "noise")
                 for i in range(12)]
        calls = []

        def fake(prompt):
            calls.append(prompt)
            rows = []
            for it in items:
                if f"### id: {it['service_id']}" in prompt:
                    rows.append({
                        "id": it["service_id"],
                        "label": "probable-real"
                        if it["label"] == "real" else "probable-noise",
                        "reason": "fake"})
            return json.dumps(rows)

        result = ai_backtest.run_backtest(items, fake, batch_size=10)
        self.assertEqual(len(calls), 2)
        self.assertTrue(result["gate_passed"])


class LoadItems(unittest.TestCase):
    def _write(self, pending, labels):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pending_path = Path(tmp.name) / "pending.json"
        labels_path = Path(tmp.name) / "labels.json"
        pending_path.write_text(json.dumps(pending))
        labels_path.write_text(json.dumps(labels))
        return pending_path, labels_path

    def test_legacy_diff_refused_by_default(self):
        pending, labels = self._write(
            [{"service_id": "a", "diff_snippet": "-$12\n+$14"}],
            {"a": "real"})
        with self.assertRaises(ValueError):
            ai_backtest.load_items(pending, labels)
        items, legacy = ai_backtest.load_items(
            pending, labels, allow_legacy=True)
        self.assertEqual(legacy, ["a"])
        self.assertEqual(len(items), 1)

    def test_exact_diff_accepted(self):
        evidence = check.flag_evidence("Pro $12/month", "Pro $14/month")
        pending, labels = self._write(
            [{"service_id": "a", **evidence}], {"a": "real"})
        items, legacy = ai_backtest.load_items(pending, labels)
        self.assertEqual(legacy, [])
        self.assertIn("$14/month", items[0]["diff_snippet"])


class ReconstructionProof(unittest.TestCase):
    def test_exact_new_text_requires_hash_match(self):
        text = "Free plan 100 requests"
        flag = {"new_hash": hashlib.sha256(
            text.lower().encode()).hexdigest()}
        self.assertTrue(ai_backtest.is_exact_new_text(flag, text))
        self.assertFalse(ai_backtest.is_exact_new_text(
            flag, "Free plan 50 requests"))
        self.assertFalse(ai_backtest.is_exact_new_text(flag, ""))
        self.assertFalse(ai_backtest.is_exact_new_text({}, text))


if __name__ == "__main__":
    unittest.main(verbosity=2)
