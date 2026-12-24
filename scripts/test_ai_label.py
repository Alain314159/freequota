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
        return [{"service_id": sid, "new_hash": f"hash-{sid}",
                 "ai_label": label, "reason": "r", "priority": 0}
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


class Resilience20261223(unittest.TestCase):
    """ai-labels.json stale 2026-12-20..23: all-or-nothing batches
    + full-queue relabelling. Batch isolation, hash cache, cap,
    and truncated-without-omitted-signal dismissal."""

    def test_failed_batch_isolated(self):
        calls = {"n": 0}
        def transport(prompt):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("429 quota")
            return json.dumps([{"id": "b", "label": "probable-noise",
                                "reason": "x"}])
        rows = ai_label.label_flags([flag("a"), flag("b")], transport,
                                    batch_size=1)
        by_id = {r["service_id"]: r for r in rows}
        self.assertEqual(by_id["a"]["ai_label"], "uncertain")
        self.assertIn("ai batch failed", by_id["a"]["reason"])
        self.assertEqual(by_id["b"]["ai_label"], "probable-noise")

    def test_cache_avoids_relabelling_same_hash(self):
        def transport(prompt):
            raise AssertionError("cached flag must not reach the AI")
        cache = {("a", "hash-a"): ("probable-noise", "banner churn")}
        rows = ai_label.label_flags([flag("a")], transport, cache=cache)
        self.assertEqual(rows[0]["ai_label"], "probable-noise")
        self.assertTrue(rows[0]["cached"])

    def test_label_cap_defers_low_priority(self):
        def transport(prompt):
            return json.dumps([{"id": "hi", "label": "probable-real",
                                "reason": "x"}])
        rows = ai_label.label_flags(
            [flag("lo", priority=1), flag("hi", priority=90)],
            transport, max_new=1)
        by_id = {r["service_id"]: r for r in rows}
        self.assertIn("deferred", by_id["lo"]["reason"])
        self.assertEqual(by_id["hi"]["ai_label"], "probable-real")

    def test_truncated_no_omitted_signal_dismissable(self):
        f = flag("x", truncated=True)
        f["omitted_signal"] = False
        f["omitted_units"] = 12
        self.assertTrue(ai_label.discardable(f, "probable-noise"))
        f["omitted_signal"] = True
        self.assertFalse(ai_label.discardable(f, "probable-noise"))
        del f["omitted_signal"]
        self.assertFalse(ai_label.discardable(f, "probable-noise"))


class Audit20261224(unittest.TestCase):
    """B2 hash keying, B3 empty reason, B4 retry, A1 shutdown."""

    def test_b2_apply_labels_keyed_by_hash_not_service(self):
        real = flag("svc"); real["new_hash"] = "hash-real"
        noise = flag("svc"); noise["new_hash"] = "hash-noise"
        rows = [{"service_id": "svc", "new_hash": "hash-noise",
                 "ai_label": "probable-noise", "reason": "banner",
                 "priority": 0}]
        kept, log, rows = ai_label.apply_labels(
            [real, noise], rows, "2026-12-24", "m")
        self.assertEqual([f["new_hash"] for f in kept], ["hash-real"])
        self.assertEqual([e["new_hash"] for e in log], ["hash-noise"])

    def test_b3_empty_reason_never_cached(self):
        previous = {"model": "m", "labels": [
            {"service_id": "a", "new_hash": "h1",
             "ai_label": "uncertain", "reason": ""},
            {"service_id": "b", "new_hash": "h2",
             "ai_label": "probable-noise", "reason": "  "},
            {"service_id": "c", "new_hash": "h3",
             "ai_label": "probable-real", "reason": "price moved"}]}
        cache = ai_label.label_cache(previous, model="m")
        self.assertEqual(list(cache), [("c", "h3")])
        self.assertEqual(ai_label.label_cache(previous, model="other"),
                         {})

    def test_b3_empty_reason_reply_is_batch_failure(self):
        def transport(prompt):
            return json.dumps([{"id": "a", "label": "probable-noise",
                                "reason": ""}])
        rows = ai_label.label_flags([flag("a")], transport)
        self.assertEqual(rows[0]["ai_label"], "uncertain")
        self.assertIn("ai batch failed", rows[0]["reason"])

    def test_b4_retry_once_on_503_and_429_only(self):
        import urllib.error
        calls = {"n": 0}
        def flaky(prompt):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.HTTPError(
                    "u", 503, "unavailable", None, None)
            return "ok"
        slept = []
        call = ai_label.transport_with_retry(
            flaky, sleep=slept.append, backoff=0.01)
        self.assertEqual(call("p"), "ok")
        self.assertEqual(calls["n"], 2)
        self.assertEqual(len(slept), 1)
        calls["n"] = 0
        def bad_request(prompt):
            calls["n"] += 1
            raise urllib.error.HTTPError("u", 400, "bad", None, None)
        with self.assertRaises(urllib.error.HTTPError):
            ai_label.transport_with_retry(
                bad_request, sleep=lambda _: None)("p")
        self.assertEqual(calls["n"], 1)

    def test_a1_shutdown_never_ai_dismissed(self):
        f = flag("x", diff="- welcome\n+ acme is shutting down")
        self.assertFalse(ai_label.discardable(f, "probable-noise"))


if __name__ == "__main__":
    unittest.main()
