#!/usr/bin/env python3
"""Cycle26: search negation/real-free, ES compare, status dates,
count bases, gate coverage, weekly suite order."""
import datetime
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from export_dataset import offer_type, service_status

SERVICES = json.loads((ROOT / "data/services.json").read_text())
BY_ID = {s["id"]: s for s in SERVICES}


def node(script):
    r = subprocess.run(["node", "-e", script], cwd=ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


class Cycle26Search(unittest.TestCase):
    def test_commercial_no_next_noun_not_inverted(self):
        out = node("""
const F = require('./site/search-core.js');
const cases = {
  'commercial use no watermark':
    {commercial_use_free:true, watermark_free:false},
  'commercial use no ads':
    {commercial_use_free:true, ads_free_tier:false},
  'commercial use no training':
    {commercial_use_free:true, trains_on_data_free:false},
  'commercial use no watermark/ads/training':
    {commercial_use_free:true, watermark_free:false,
     ads_free_tier:false, trains_on_data_free:false},
  'uso comercial sin marca de agua/anuncios/entrenamiento':
    {commercial_use_free:true, watermark_free:false,
     ads_free_tier:false, trains_on_data_free:false},
  'sin anuncios ni entrenamiento':
    {ads_free_tier:false, trains_on_data_free:false},
  'commercial use no': {commercial_use_free:false},
};
for (const [q, want] of Object.entries(cases)) {
  const got = F.parseQuery(q).require;
  if (JSON.stringify(got) !== JSON.stringify(want) &&
      JSON.stringify(Object.entries(got).sort()) !==
      JSON.stringify(Object.entries(want).sort()))
    throw new Error(q + ' -> ' + JSON.stringify(got));
}
console.log('ok');""")
        self.assertIn("ok", out)

    def test_real_free_phrases(self):
        out = node("""
const F = require('./site/search-core.js');
const data = require('./site/data/services.json');
const real = data.filter(s => F.isRealFree(s)).length;
for (const q of ['gratis de verdad', 'truly free', 'real free',
                 'real free tier', 'gratuito de verdad']) {
  const r = F.coreSearch(data, {q});
  if (r.list.length !== real)
    throw new Error(q + ' -> ' + r.list.length + ' != ' + real);
  if (!r.list.every(s => F.isRealFree(s))) throw new Error(q);
}
const inm = F.coreSearch(data, {q: 'inmobiliarias gratis de verdad'});
if (!inm.list.length) throw new Error('inmobiliarias -> 0');
if (!inm.list.every(s => F.isRealFree(s))) throw new Error('inm real');
console.log(real, inm.list.length);""")
        real, inm = out.split()
        self.assertGreater(int(real), 0)
        self.assertGreater(int(inm), 0)

    def test_compare_es_and_hidden_unknown_labels(self):
        out = node("""
const app = require('./site/app.js');
const data = require('./site/data/services.json');
app.state.lang = 'es';
const labels = app.compareRows(data.slice(0, 2)).map(r => r.label);
for (const want of ['Estado del servicio', 'Categoría', 'Pide tarjeta',
                    'Uso comercial en el nivel gratuito', 'Verificado'])
  if (!labels.includes(want)) throw new Error('missing ' + want);
for (const en of ['Service status', 'Card required', 'Verified'])
  if (labels.includes(en)) throw new Error('untranslated ' + en);
console.log('ok');""")
        self.assertIn("ok", out)
        src = (ROOT / "site/app.js").read_text()
        self.assertIn("Ocultos por dato desconocido:", src)
        self.assertIn("INTENT_LABELS_ES", src)
        self.assertNotIn("Ocultos solo porque un valor es desconocido", src)


class Cycle26Data(unittest.TestCase):
    def test_service_status_dates(self):
        cases = {"inception-labs-mercury": "closed",   # wound down/ended
                 "copy-ai": "open",        # free PLAN sunset, service live
                 "visily": "closed",       # shutdown 2026-10-31 (past)
                 "deno-deploy": "winding_down",
                 "cline": "winding_down",
                 "drift-salesloft": "winding_down"}
        # Explicit as-of date: status-by-calendar must not rot as
        # shutdown dates pass (Mem 2027-01-15 broke this class).
        for sid, want in cases.items():
            self.assertEqual(
                service_status(BY_ID[sid], datetime.date(2026, 12, 30)),
                want, sid)
        self.assertEqual(offer_type(BY_ID["copy-ai"]), "paid_only")
        # The calendar decides: Mem is closed after its shutdown date.
        self.assertEqual(
            service_status(BY_ID["mem"], datetime.date(2027, 2, 1)),
            "closed")
        self.assertEqual(
            service_status(BY_ID["mem"], datetime.date(2026, 12, 30)),
            "winding_down")

    def test_count_partition_bases(self):
        real = sum(offer_type(s) == "recurring_free"
                   and service_status(s) == "open" for s in SERVICES)
        finite = sum(offer_type(s) == "finite_free"
                     and service_status(s) == "open" for s in SERVICES)
        winding = sum(s.get("has_free_tier")
                      and service_status(s) == "winding_down"
                      for s in SERVICES)
        no_free = sum(not s.get("has_free_tier") for s in SERVICES)
        self.assertEqual(real + finite + winding + no_free, len(SERVICES))
        for rel in ("README.md", "site/data/schema.md",
                    "data/hf-kaggle/README.md", "site/es/index.html",
                    "site/statistics/index.html",
                    "site/es/statistics/index.html"):
            body = (ROOT / rel).read_text()
            self.assertNotIn("se listan con honestidad como sin", body, rel)
            self.assertNotIn("listed honestly as having none", body, rel)


class Cycle26Qa(unittest.TestCase):
    def test_seo_main_at_end(self):
        src = (ROOT / "scripts/test_gen_pages_seo.py").read_text()
        self.assertGreater(src.index('if __name__ == "__main__":'),
                           src.index("class Cycle16Test"))

    def test_confidence_hreflang_and_gate_coverage(self):
        conf = (ROOT / "site/confidence/index.html").read_text()
        self.assertIn('hreflang="en" '
                      'href="https://freequota.pages.dev/confidence/"',
                      conf)
        self.assertIn('hreflang="x-default"', conf)
        gate = (ROOT / "scripts/publish_gate.py").read_text()
        for check in ("sitemap_no_duplicates",
                      "sitemap_segments_match_index",
                      "hreflang_reciprocal", "internal_links_resolve",
                      "free_hubs_counts_real_free",
                      "assets_versioned_and_cached"):
            self.assertIn(check, gate)
        self.assertIn('rglob("*.html")', gate)
        self.assertFalse((ROOT / "site/confidence.html").exists())
        self.assertIn("/confidence.html /confidence/ 301",
                      (ROOT / "site/_redirects").read_text())

    def test_weekly_suite_after_regeneration_full(self):
        weekly = (ROOT / ".github/workflows/weekly-check.yml").read_text()
        self.assertLess(weekly.index("Regenerate site pages"),
                        weekly.index("Full test suite"))
        self.assertLess(weekly.index("Full test suite"),
                        weekly.index("Publish gate"))
        self.assertIn("for f in scripts/test_*.py", weekly)
        self.assertIn("sync_search_core.py --check", weekly)


if __name__ == "__main__":
    unittest.main()
