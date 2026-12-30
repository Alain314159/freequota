#!/usr/bin/env python3
"""Cycle29: verbal/plural/neutral search, region, completeness, QA."""
import json, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

def parse(q):
    out = subprocess.check_output(
        ["node", "-e",
         "const F=require('./site/search-core.js');"
         "const p=F.parseQuery(process.argv[1]);"
         "console.log(JSON.stringify(p))", q],
        cwd=ROOT, text=True)
    return json.loads(out)

class Cycle29Search(unittest.TestCase):
    def test_neutral_both_sides(self):
        for q in ("con anuncios o sin anuncios", "sin tarjeta o con tarjeta",
                  "with ads or without ads", "anuncios o sin anuncios",
                  "con o sin tarjeta"):
            p = parse(q)
            self.assertTrue(p["neutral"], q)
            self.assertIsNone(p["union"], q)
            self.assertEqual(p["groups"], [], q)
    def test_neutral_list(self):
        p = parse("con o sin tarjeta ni anuncios")
        self.assertTrue(p["neutral"])
        self.assertEqual(p["require"].get("ads_free_tier"), False)
    def test_verbal_negation(self):
        self.assertEqual(parse("no tiene anuncios")["require"].get("ads_free_tier"), False)
        self.assertTrue(parse("doesn't require a card")["noCard"])
        self.assertEqual(parse("entrenamiento no quiero")["require"].get("trains_on_data_free"), False)
        self.assertTrue(parse("card not needed")["noCard"])
    def test_no_free_inversions(self):
        for q in ("gratuito no", "gratis no", "free no", "no gratuito",
                  "no tiene plan gratuito", "doesn't have a free tier",
                  "no es gratuito"):
            p = parse(q)
            self.assertTrue(p["noFreeOnly"], q)
            self.assertFalse(p["freeOnly"], q)
    def test_postposed_yes(self):
        self.assertTrue(parse("expiry yes")["hasExpire"])
        self.assertTrue(parse("signup yes")["signupRequired"])
        self.assertTrue(parse("creditos si")["creditOnly"])
        self.assertTrue(parse("cerrado si")["closedOnly"])
        self.assertEqual(parse("cards yes")["require"].get("card_required"), True)
        for q in ("expiry yes", "signup yes", "creditos si", "cerrado si", "cards yes"):
            self.assertEqual(parse(q)["groups"], [], q)
    def test_plurals(self):
        self.assertEqual(parse("credit cards")["require"].get("card_required"), True)
        self.assertTrue(parse("sin accounts")["noSignup"])
    def test_si_antepuesto(self):
        p = parse("no tiene anuncios pero si tarjeta")
        self.assertEqual(p["require"].get("ads_free_tier"), False)
        self.assertEqual(p["require"].get("card_required"), True)
        self.assertEqual(p["groups"], [])

class Cycle29Data(unittest.TestCase):
    def test_completeness_three_states(self):
        from export_dataset import listing_completeness
        c = listing_completeness({"has_free_tier": False, "expires": None,
                                  "free_tier": "No free tier",
                                  "verified_at": "2026-12-30"})
        self.assertEqual(c["not_applicable"], ["expires"])
        self.assertNotIn("expires", c["present"])
        c2 = listing_completeness({"has_free_tier": True,
                                   "expires": "unknown: pages disagree",
                                   "verified_at": "2027-06-01"})
        self.assertIn("expires", c2["missing"])
        self.assertIn("verified_at_fresh", c2["missing"])
    def test_region_ukraine(self):
        from structured_fields import region_fields
        ua = region_fields({"regions": "Ukraine is listed except Crimea, Donetsk and Luhansk oblasts of Ukraine"})
        self.assertNotIn("UA", ua["excluded_countries"])
        exa = region_fields({"regions": "Not available in Crimea, Cuba, Ukraine and Venezuela"})
        self.assertIn("UA", exa["excluded_countries"])

if __name__ == "__main__":
    unittest.main()
