#!/usr/bin/env python3
"""Cycle27: negation lists/ni/neither/libre-de/training-free/but,
real-free adverbs, codigo/videos taxonomy, country-selector
contradiction, unknown chip/ids, ES cards, compare lite, donate 72h,
sponsor API failure, claim double-click, hidden_unknown offer_type
scope, cache/asset v27, gate coverage, workflow pins."""
import datetime
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from export_dataset import service_status

SERVICES = json.loads((ROOT / "data/services.json").read_text())
BY_ID = {s["id"]: s for s in SERVICES}


def node(script):
    r = subprocess.run(["node", "-e", script], cwd=ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


class Cycle27Search(unittest.TestCase):
    def test_negations(self):
        out = node("""
const F = require('./site/search-core.js');
const data = require('./site/data/services.json');
const chk = (q, fn) => { const p = F.parseQuery(q);
  if (!fn(p)) throw new Error(q + ' -> ' + JSON.stringify(p)); };
// free trial + no card: trial offer, no card, NOT no-trial
chk('free trial no card', p => p.trialOnly && p.noCard && !p.noTrial);
chk('sin prueba ni tarjeta', p => p.noTrial && p.noCard && !p.trialOnly);
chk('neither trial nor card', p => p.noTrial && p.noCard);
chk('neither ads nor training', p =>
  p.require.ads_free_tier === false && p.require.trains_on_data_free === false);
chk('ni anuncios ni entrenamiento', p =>
  p.require.ads_free_tier === false && p.require.trains_on_data_free === false);
// comma lists negate every noun
for (const q of ['sin tarjeta, anuncios ni entrenamiento',
                 'sin tarjeta, anuncios, entrenamiento',
                 'no card, ads, training'])
  chk(q, p => p.noCard && p.require.ads_free_tier === false &&
              p.require.trains_on_data_free === false);
chk('without a credit card or ads', p =>
  !p.union && p.noCard && p.require.ads_free_tier === false);
for (const q of ['commercial not allowed', 'commercial use not allowed',
                 'no commercial', 'not commercial'])
  chk(q, p => p.require.commercial_use_free === false && !p.groups.length);
chk('libre de anuncios', p => p.require.ads_free_tier === false && !p.groups.length);
chk('libre de tarjeta', p => p.noCard && !p.groups.length);
chk('libre de marca de agua', p => p.require.watermark_free === false);
chk('training-free', p =>
  p.require.trains_on_data_free === false && !p.freeOnly);
chk('ads-free but commercial', p =>
  p.require.ads_free_tier === false &&
  p.require.commercial_use_free === true && !p.groups.length);
chk('free but no card', p => p.freeOnly && p.noCard && !p.groups.length);
// behaviour: results honour the negations on confirmed values
const r = F.coreSearch(data, {q: 'free trial no card'});
if (!r.list.length || !r.list.every(s =>
    s.offer_type === 'trial_credit' && s.card_required === false))
  throw new Error('free trial no card results');
console.log('ok');""")
        self.assertIn("ok", out)

    def test_real_free_and_taxonomy(self):
        out = node("""
const F = require('./site/search-core.js');
const data = require('./site/data/services.json');
const real = data.filter(s => F.isRealFree(s)).length;
for (const q of ['realmente gratis', 'totalmente gratis',
                 'completamente gratis', 'completely free',
                 'totally free', '100% free', '100 % gratis']) {
  const r = F.coreSearch(data, {q});
  if (r.list.length !== real || !r.list.every(s => F.isRealFree(s)))
    throw new Error(q + ' -> ' + r.list.length + ' != ' + real);
}
const n = q => F.coreSearch(data, {q}).list.length;
if (n('codigo') !== n('code')) throw new Error('codigo != code');
if (n('videos') !== n('video')) throw new Error('videos != video');
if (F.parseQuery('codigo').taxonomy !== 'code') throw new Error('codigo tax');
if (F.parseQuery('videos').taxonomy !== 'video') throw new Error('videos tax');
console.log('ok');""")
        self.assertIn("ok", out)

    def test_country_selector_contradiction_and_offer_scope(self):
        out = node("""
const F = require('./site/search-core.js');
const data = require('./site/data/services.json');
const r = F.coreSearch(data, {q: 'no disponible en Cuba', country: 'CU'});
if (r.contradiction !== 'country' || r.list.length)
  throw new Error('selector contradiction ' + JSON.stringify(r.contradiction));
const ok = F.coreSearch(data, {q: 'no disponible en Cuba', country: 'MX'});
if (ok.contradiction) throw new Error('MX must not contradict CU exclusion');
// hidden_unknown bounded by offer_type scope
const scoped = F.coreSearch(data, {q: 'sin tarjeta', offerType: 'trial_credit'});
const manual = data.filter(s => s.offer_type === 'trial_credit' &&
  s.card_required === null).length;
if ((scoped.hiddenUnknown.card_required || 0) !== manual)
  throw new Error('scoped hidden ' + JSON.stringify(scoped.hiddenUnknown) +
                  ' != ' + manual);
if (!scoped.list.every(s => s.offer_type === 'trial_credit'))
  throw new Error('scoped list');
console.log('ok');""")
        self.assertIn("ok", out)


class Cycle27Ui(unittest.TestCase):
    def test_chip_unknown_and_es_cards_and_compare_lite(self):
        out = node("""
const app = require('./site/app.js');
const lite = require('./site/data/services-lite.json');
app.state.lang = 'es'; app.state.q = 'tarjeta desconocida';
const labels = app.activeFilters().map(x => x[1]);
if (!labels.some(l => l.includes('Requisito de tarjeta desconocido')))
  throw new Error('chip label ' + labels);
if (labels.some(l => l.startsWith('Tarjeta requerida')))
  throw new Error('chip positive label ' + labels);
const html = app.cardHtml({...lite[0], free_models: 'X', paid_models: 'Y',
  benchmark: 'B', best_for: 'Z', regions: 'R', notes: 'N',
  listing_completeness_missing: ['card_required']});
for (const want of ['Modelos', 'El pago desbloquea', 'Ideal para',
                    'fuente oficial', 'reportar un error',
                    'Completitud de la ficha', 'requisito de tarjeta'])
  if (!html.includes(want)) throw new Error('card ES missing ' + want);
for (const bad of ['Paid unlocks', 'Best for:', 'official source',
                   'report an error', 'Listing completeness', 'card_required'])
  if (html.includes(bad)) throw new Error('card ES leaks ' + bad);
const rows = Object.fromEntries(
  app.compareRows([lite[0], lite[1]]).map(r => [r.label, r.values]));
if (!rows['Notas'].every(v => v.includes('cargando')))
  throw new Error('compare lite notes ' + rows['Notas']);
if (!rows['Estado del servicio'].every(v => v.includes('cargando')))
  throw new Error('compare lite status');
if (JSON.stringify(rows).includes('card_required'))
  throw new Error('compare raw field name');
console.log('ok');""")
        self.assertIn("ok", out)

    def test_unknown_ids_notice_popstate_path(self):
        # readUrlState is the load+popstate path; behaviour, not strings.
        out = node("""
const app = require('./site/app.js');
const lite = require('./site/data/services-lite.json');
app.state.services = lite; app.state.loaded = true;
global.location = {search: '?compare=' + lite[0].id + ',no-such-service-xyz' +
  '&stack=also-missing-xyz,' + lite[1].id};
app.readUrlState();
if (!app.state.linkNotice.includes('no-such-service-xyz') ||
    !app.state.linkNotice.includes('also-missing-xyz'))
  throw new Error('notice ' + app.state.linkNotice);
if (app.state.compare.includes('no-such-service-xyz'))
  throw new Error('unknown kept');
global.location = {search: '?compare=' + lite[0].id};
app.readUrlState();
if (app.state.linkNotice) throw new Error('stale notice');
console.log('ok');""")
        self.assertIn("ok", out)

    def test_donate_72_sponsor_claim(self):
        app = (ROOT / "site/app.js").read_text()
        self.assertIn("within 72 hours", app)
        self.assertNotIn("within 24 hours", app)
        analytics = (ROOT / "site/analytics.js").read_text()
        self.assertIn("sponsorFailed", analytics)
        self.assertIn("if (!r.ok) throw", analytics)
        gen = (ROOT / "scripts/gen_pages.py").read_text()
        self.assertIn("if (busy) return", gen)
        self.assertIn("if (verifying || !pending) return", gen)
        self.assertIn("pending = null; // token consumed", gen)


class Cycle27DataQa(unittest.TestCase):
    def test_mem_date_explicit(self):
        self.assertEqual(
            service_status(BY_ID["mem"], datetime.date(2026, 12, 30)),
            "winding_down")
        self.assertEqual(
            service_status(BY_ID["mem"], datetime.date(2027, 1, 16)),
            "closed")
        core = (ROOT / "site/search-core.js").read_text()
        self.assertIn("(430 has_free_tier vs 417 real)", core)
        self.assertNotIn("431 has_free_tier", core)

    def test_cache_asset_v27(self):
        # Pattern, not a pinned cycle: later cycles bump both together
        # (cycle28 meta-guard asserts they still agree).
        cache = re.search(r'CACHE_VERSION = "(\d+)"',
                          (ROOT / "worker/src/cache-proxy.js").read_text())
        asset = re.search(r'ASSET_VERSION = "(\d+)"',
                          (ROOT / "scripts/gen_pages.py").read_text())
        self.assertTrue(cache and asset and int(cache.group(1)) >= 27)
        self.assertEqual(cache.group(1), asset.group(1))
        for f in ("ia3_a", "ideas2", "quarantine", "response2_a",
                  "response_a", "system_improvements", "ia3_b", "ia4b",
                  "response3_a", "response3_b"):
            self.assertNotIn("styles.css?v=26",
                             (ROOT / f"scripts/{f}.py").read_text(), f)
            self.assertNotIn("/styles.css>", (ROOT / f"scripts/{f}.py").read_text(), f)
            self.assertNotIn("/styles.css'>", (ROOT / f"scripts/{f}.py").read_text(), f)

    def test_gate_and_workflows(self):
        gate = (ROOT / "scripts/publish_gate.py").read_text()
        for check in ("load_no_errors", "sitemap_xml_lastmod",
                      "canonical_self_no_duplicates_xdefault_en",
                      "internal_links_resolve"):
            self.assertIn(check, gate)
        self.assertIn("redirect_dests", gate)
        self.assertIn("no such id", gate)
        fed = (ROOT / ".github/workflows/federated-ci.yml").read_text()
        self.assertIn("sync_search_core.py --check", fed)
        self.assertIn("observatorio/tests/test_observatorio.py", fed)
        huellas = (ROOT / ".github/workflows/huellas-shadow.yml").read_text()
        self.assertIn("actions/setup-python@", huellas)
        weekly = (ROOT / ".github/workflows/weekly-check.yml").read_text()
        self.assertIn("--require-hashes -r .github/requirements-weekly.txt",
                      weekly)
        req = (ROOT / ".github/requirements-weekly.txt").read_text()
        # Pattern, not a pinned version: Dependabot bumps pyarrow
        # (18.1.0 -> 27.0.0) with fresh hashes; the guard is that the
        # pin stays exact + hash-covered, never a range.
        self.assertRegex(req, r"(?m)^pyarrow==\d+\.\d+\.\d+ \\$")
        self.assertGreaterEqual(req.count("--hash=sha256:"), 2)
        for h in re.findall(r"--hash=sha256:([0-9a-f]+)", req):
            self.assertEqual(len(h), 64)
        dep = (ROOT / ".github/dependabot.yml").read_text()
        self.assertIn("github-actions", dep)
        self.assertIn("package-ecosystem: pip", dep)


if __name__ == "__main__":
    unittest.main()
