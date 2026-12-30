import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import ia4a
from datetime import timedelta as _td

BASE = {"id": "x", "name": "X", "url": "https://x.example/pricing",
        "source_url": "https://x.example/pricing", "verified_at": str(ia4a.TODAY - _td(days=5)),
        "has_free_tier": True, "card_required": False, "expires": "never",
        "free_tier": "100 req/day free", "notes": ""}

class T(unittest.TestCase):
    def test_clean_no_contradiction(self):
        self.assertEqual(ia4a.contradictions(dict(BASE)), [])
    def test_card_contradiction(self):
        s = dict(BASE, notes="A payment method required to start.")
        self.assertIn("card-false-but-text-requires", [c["rule"] for c in ia4a.contradictions(s)])
    def test_badge_domain_and_age(self):
        self.assertTrue(ia4a.badge_eligible(dict(BASE)))
        self.assertFalse(ia4a.badge_eligible(dict(BASE, source_url="https://other.example/")))
        from datetime import timedelta
        self.assertFalse(ia4a.badge_eligible(
            dict(BASE, verified_at=str(ia4a.TODAY - timedelta(days=200)))))
    def test_ct_chain_tamper_breaks_head(self):
        ch = [{"date": "2026-12-20", "service_id": "x", "summary": "a"}]
        h1 = ia4a.ct_chain(ch)["head"]
        ch[0]["summary"] = "tampered"
        self.assertNotEqual(h1, ia4a.ct_chain(ch)["head"])
    def test_watch_window(self):
        from datetime import timedelta
        w = ia4a.watch_window(
            [{"date": str(ia4a.TODAY - timedelta(days=2)), "service_id": "x"},
             {"date": str(ia4a.TODAY - timedelta(days=60)), "service_id": "y"}])
        self.assertEqual([x["service_id"] for x in w], ["x"])
    def test_real_build(self):
        r = ia4a.build()
        self.assertEqual(r["services"], 628)
        import json as _json
        _ch = _json.loads((Path(__file__).parent.parent / "data/changes.json").read_text())
        self.assertEqual(len(r["ct_log"]["entries"]), len(_ch))
        self.assertGreater(r["official_badge"]["eligible"], 0)

    def test_card_negations_not_contradictions(self):
        for notes in ("No credit card required.", "No card required to start.",
                      "Signup without a card; card not required.",
                      "Free plan, never requires a card."):
            s = dict(BASE, notes=notes)
            self.assertNotIn("card-false-but-text-requires",
                             [c["rule"] for c in ia4a.contradictions(s)], notes)
    def test_evidence_fragment_contains_match(self):
        s = dict(BASE, notes="x " * 200 + "a payment method required here")
        ev = [c["evidence"] for c in ia4a.contradictions(s)
              if c["rule"] == "card-false-but-text-requires"]
        self.assertTrue(ev and "payment method required" in ev[0])
    def test_today_is_real_date(self):
        from datetime import date
        self.assertEqual(ia4a.TODAY, date.today())

if __name__ == "__main__":
    unittest.main()
