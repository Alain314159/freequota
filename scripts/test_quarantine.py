#!/usr/bin/env python3
"""Unit tests for quarantine.classify/render (synthetic records only)."""
import pathlib
import sys
import unittest
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import quarantine as q

TODAY = date(2026, 12, 29)


def svc(sid, **kw):
    base = {"id": sid, "name": sid.title(), "has_free_tier": True,
            "card_required": False, "expires": "never",
            "verified_at": "2026-12-20",
            "source_url": "https://example.com/pricing"}
    base.update(kw)
    return base


class Classify(unittest.TestCase):
    def kinds(self, services, changes=(), conflicts=()):
        out = q.classify(services, list(changes), list(conflicts), TODAY)
        return {sid: [k for k, _, _ in rs] for sid, rs in out.items()}

    def test_clean_service_not_quarantined(self):
        self.assertEqual(self.kinds([svc("ok")]), {})

    def test_dead_and_future_shutdown(self):
        out = self.kinds([
            svc("gone", expires="shut down 2025-12-31"),
            svc("soon", expires="shuts down 2027-01-15"),
            svc("winding", expires="winding down, only through 2026-12-28"),
        ])
        self.assertEqual(out["gone"], ["dead"])
        self.assertEqual(out["soon"], ["uncertain"])  # announced, not dead yet
        self.assertEqual(out["winding"], ["dead"])

    def test_expired_date_but_not_reset_or_trial_wording(self):
        out = self.kinds([
            svc("ended", expires="free quota valid until 2026-12-01"),
            svc("reset", expires="monthly reset"),
            svc("trial", has_free_tier=False, expires="trial 7 days"),
            svc("future", expires="claimable until 2026-12-31"),
            # A read date in the text is not an expiry date.
            svc("readdate", expires="Trial minutes expire 7 days after "
                "account creation (per terms summarized in December "
                "2026 reads)"),
            svc("announced", expires="Service shutdown announced for "
                "around April 2027"),
        ])
        self.assertEqual(out["ended"], ["expired"])
        self.assertNotIn("reset", out)
        self.assertNotIn("trial", out)
        self.assertNotIn("future", out)
        self.assertNotIn("readdate", out)
        self.assertEqual(out["announced"], ["uncertain"])

    def test_conflict_and_flagged_change_without_republishing(self):
        services = [svc("clash"), svc("flag")]
        changes = [{"service_id": "flag", "date": "2026-12-28",
                    "type": "flagged", "summary": "SECRET UNVERIFIED CLAIM",
                    "source_url": "https://example.com/"}]
        conflicts = [{"service_id": "clash", "field": "card_required"}]
        out = q.classify(services, changes, conflicts, TODAY)
        self.assertEqual([k for k, _, _ in out["clash"]], ["conflict"])
        self.assertIn("card_required", out["clash"][0][1])
        self.assertEqual([k for k, _, _ in out["flag"]], ["conflict"])
        page = q.render(services, out, TODAY, "en")
        self.assertNotIn("SECRET UNVERIFIED CLAIM", page)
        self.assertIn("not published as fact", page)

    def test_stale_threshold_and_missing_date(self):
        out = self.kinds([
            svc("old", verified_at="2026-09-01"),       # 119 days
            svc("edge", verified_at="2026-09-30"),      # exactly 90: not stale
            svc("nodate", verified_at=None),
        ])
        self.assertEqual(out["old"], ["stale"])
        self.assertNotIn("edge", out)
        self.assertEqual(out["nodate"], ["stale"])

    def test_uncertain_only_when_decision_relevant(self):
        out = self.kinds([
            svc("card", card_required=None),
            svc("noexpiry", expires=None),
            svc("unconf", expires="one-time credits (unconfirmed)"),
            svc("nofree", has_free_tier=False, card_required=None,
                expires=None),
        ])
        self.assertEqual(out["card"], ["uncertain"])
        self.assertEqual(out["noexpiry"], ["uncertain"])
        self.assertEqual(out["unconf"], ["uncertain"])
        self.assertNotIn("nofree", out)

    def test_verified_change_after_verification(self):
        changes = [{"service_id": "ok", "date": "2026-12-24",
                    "summary": "x", "source_url": "https://example.com/"}]
        out = self.kinds([svc("ok")], changes)
        self.assertEqual(out["ok"], ["uncertain"])

    def test_render_bilingual_escaped_and_notify_form(self):
        services = [svc("card", name="<b>Card</b>", card_required=None,
                        source_url="javascript:alert(1)")]
        out = q.classify(services, [], [], TODAY)
        en = q.render(services, out, TODAY, "en")
        es = q.render(services, out, TODAY, "es")
        self.assertIn("/quarantine/", en)
        self.assertIn('hreflang="es"', en)
        self.assertIn("/es/cuarentena/", es)
        self.assertIn("&lt;b&gt;Card&lt;/b&gt;", en)
        self.assertNotIn("javascript:", en)
        self.assertIn("/api/notify/subscribe", en)
        self.assertIn("card_unknown", es)
        self.assertIn("Tarjeta desconocida", es)


if __name__ == "__main__":
    unittest.main()
