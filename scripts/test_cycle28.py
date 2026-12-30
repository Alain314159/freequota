#!/usr/bin/env python3
"""Cycle28: free of/from + no-noun/without negations, hyphen/colon,
registro/vencimiento/cerrado lists with Oxford/;/&/+ separators,
tampoco/either + quantifiers, registro libre/signup-free, asymmetric
contradictions + symmetric chip text, chip removal strips only the
intent; /data/+/services/ 211 partition + gate, parquet regenerated,
manifest over every served file, historical changes in API, alias
changes sort/scrub/pagination, data dictionary, CORS/cache headers,
generated_at, over_limit explicit null; dependabot pyarrow pattern,
gate badge-wildcard/srcset/fragment-without-slash/load detail,
mutation tests, persist-credentials/concurrency/if-no-files,
meta-guard workflow tests, cache/asset v28."""
import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def node(script):
    r = subprocess.run(["node", "-e", script], cwd=ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


class Cycle28Search(unittest.TestCase):
    def test_negation_forms(self):
        out = node("""
const F = require('./site/search-core.js');
const data = require('./site/data/services.json');
const chk = (q, fn) => { const p = F.parseQuery(q);
  if (!fn(p)) throw new Error(q + ' -> ' + JSON.stringify(p)); };
// free of/from never inverts into the positive noun
chk('free of ads', p => p.require.ads_free_tier === false && !p.freeOnly);
chk('free from ads', p => p.require.ads_free_tier === false);
chk('free of card', p => p.noCard && !p.require.card_required);
chk('free from training', p => p.require.trains_on_data_free === false);
chk('free of watermark', p => p.require.watermark_free === false);
chk('free of commercial use', p => p.require.commercial_use_free === false);
chk('free of trial', p => p.noTrial && !p.trialOnly);
chk('free from signup', p => p.noSignup);
chk('free of charge', p => p.freeOnly && !p.groups.length);
chk('sin coste', p => p.freeOnly);
// no + Spanish noun / without-forms
chk('no tarjeta', p => p.noCard && !p.require.card_required);
chk('no marca de agua', p => p.require.watermark_free === false);
chk('no uso comercial', p => p.require.commercial_use_free === false);
chk('no registro', p => p.noSignup);
chk('no vencimiento', p => p.noExpire);
chk('without commercial', p => p.require.commercial_use_free === false && !p.groups.length);
chk('without credits', p => p.noTrial && !p.groups.length);
chk('without expiry', p => p.noExpire && !p.groups.length);
chk('without advertisements', p => p.require.ads_free_tier === false);
chk('without credit cards', p => p.noCard);
chk('sin anuncios publicitarios', p => p.require.ads_free_tier === false && !p.groups.length);
chk('sin tarjeta bancaria', p => p.noCard && !p.groups.length);
chk('without training data', p => p.require.trains_on_data_free === false && !p.taxonomy);
// hyphen / colon
chk('no-ads', p => p.require.ads_free_tier === false);
chk('sin: anuncios', p => p.require.ads_free_tier === false);
chk('no: ads', p => p.require.ads_free_tier === false);
chk('sin tarjeta: anuncios', p => p.noCard && p.require.ads_free_tier === false);
chk('sin tarjeta - anuncios', p => p.noCard && p.require.ads_free_tier === false);
// registro/vencimiento/cerrado lists, Oxford + ; & + separators
for (const q of ['sin registro ni tarjeta', 'sin registro, tarjeta ni anuncios',
                 'sin registro; tarjeta; anuncios', 'sin registro & tarjeta',
                 'sin registro + tarjeta + anuncios',
                 'sin registro, tarjeta, and anuncios'])
  chk(q, p => p.noSignup && p.noCard);
for (const q of ['sin vencimiento ni tarjeta',
                 'sin vencimiento, tarjeta, anuncios',
                 'sin vencimiento; tarjeta; anuncios',
                 'sin vencimiento & tarjeta & anuncios'])
  chk(q, p => p.noExpire && p.noCard);
for (const q of ['no cerrado ni tarjeta', 'not closed nor ads',
                 'sin cerrado; tarjeta; anuncios', 'sin cerrado & tarjeta'])
  chk(q, p => p.excludeClosed && (p.noCard || p.require.ads_free_tier === false));
chk('sin tarjeta, anuncios, and entrenamiento', p =>
  p.noCard && p.require.ads_free_tier === false &&
  p.require.trains_on_data_free === false);
chk('no card & ads + training', p =>
  p.noCard && p.require.ads_free_tier === false &&
  p.require.trains_on_data_free === false);
// tampoco/either verbal + quantifiers
chk('tampoco quiero anuncios', p => p.require.ads_free_tier === false && !p.groups.length);
chk('anuncios tampoco', p => p.require.ads_free_tier === false);
chk('no quiero anuncios tampoco', p => p.require.ads_free_tier === false && !p.groups.length);
chk('tarjeta tampoco', p => p.noCard);
chk('no ads either', p => p.require.ads_free_tier === false && !p.groups.length);
chk("don't want a card either", p => p.noCard && !p.groups.length);
chk('I do not want ads either', p => p.require.ads_free_tier === false);
chk('ningun anuncio', p => p.require.ads_free_tier === false);
chk('ninguna tarjeta', p => p.noCard);
chk('sin ningun anuncio', p => p.require.ads_free_tier === false);
chk('not any ads', p => p.require.ads_free_tier === false);
chk('without any card', p => p.noCard);
// registro libre / signup-free
for (const q of ['registro libre', 'libre de registro', 'signup-free',
                 'sign-up-free', 'registration-free', 'account-free',
                 'sin necesidad de registro', 'no hace falta registrarse',
                 'no need to sign up'])
  chk(q, p => p.noSignup && !p.freeOnly);
// behaviour: free-of-ads results really have no ads confirmed
const r = F.coreSearch(data, {q: 'free of ads'});
if (!r.list.length || !r.list.every(s => s.ads_free_tier === false))
  throw new Error('free of ads results');
console.log('ok');""")
        self.assertIn("ok", out)

    def test_asymmetric_contradictions(self):
        out = node("""
const F = require('./site/search-core.js');
const data = require('./site/data/services.json');
const contra = (f, kind) => { const r = F.coreSearch(data, f);
  if (r.contradiction !== kind || r.list.length)
    throw new Error(JSON.stringify(f) + ' -> ' + r.contradiction + '/' + r.list.length); };
contra({q: 'sin prueba prueba'}, 'trial');
contra({q: 'prueba sin prueba'}, 'trial');
contra({q: 'cerrado sin cerrado'}, 'closed');
contra({q: 'sin cerrado cerrado'}, 'closed');
contra({q: 'sin registro con registro'}, 'signup');
contra({q: 'con registro sin registro'}, 'signup');
contra({q: 'registro sin registro'}, 'signup');
contra({q: 'sin vencimiento vencimiento'}, 'expiry');
contra({q: 'solo api solo app'}, 'access');
contra({q: 'tarjeta desconocida', card: 'false'}, 'card');
contra({q: 'sin anuncios con anuncios'}, 'ads');
contra({q: 'con anuncios sin anuncios'}, 'ads');
console.log('ok');""")
        self.assertIn("ok", out)

    def test_chip_removes_only_intent(self):
        out = node("""
const app = require('./site/app.js');
const eq = (got, want) => { if (got !== want)
  throw new Error(JSON.stringify(got) + ' != ' + JSON.stringify(want)); };
eq(app.removeIntentFromQuery('chat sin tarjeta', 'noCard'), 'chat');
eq(app.removeIntentFromQuery('sin tarjeta ni anuncios', 'noCard'), 'sin anuncios');
eq(app.removeIntentFromQuery('sin tarjeta ni anuncios', 'req:ads_free_tier:false'), 'sin tarjeta');
eq(app.removeIntentFromQuery('fotos gratis sin anuncios', 'freeOnly'), 'fotos sin anuncios');
eq(app.removeIntentFromQuery('chat sin registro', 'noSignup'), 'chat');
// chip keys name the intent; contradiction text is symmetric
app.state.q = 'chat sin tarjeta';
const keys = app.activeFilters().map(x => x[0]);
if (!keys.includes('q:noCard')) throw new Error('keys ' + keys);
for (const kind of ['card','ads','commercial','closed','signup','expiry','trial']) {
  const txt = app.contradictionText(kind);
  if (!txt || /is on, but/.test(txt)) throw new Error(kind + ' text: ' + txt);
}
console.log('ok');""")
        self.assertIn("ok", out)


class Cycle28Data(unittest.TestCase):
    def test_partition_and_manifest_and_alias(self):
        services = json.loads((ROOT / "data/services.json").read_text())
        manifest = json.loads((ROOT / "site/data/manifest.json").read_text())
        self.assertRegex(manifest["generated_at"], r"^\d{4}-\d{2}-\d{2}$")
        part = (manifest["with_real_free_tier"], manifest["finite_free_open"],
                manifest["winding_down_with_free_tier"],
                manifest["without_free_tier"])
        self.assertEqual(sum(part), len(services))
        # every served data/API file hashed with served bytes
        for d in ("site/data", "site/api"):
            for f in (ROOT / d).rglob("*"):
                if not f.is_file():
                    continue
                rel = f.relative_to(ROOT).as_posix()
                if rel == "site/data/manifest.json":
                    continue
                meta = manifest["files"].get(rel)
                self.assertIsNotNone(meta, rel)
                self.assertEqual(meta["sha256"],
                                 hashlib.sha256(f.read_bytes()).hexdigest(), rel)
                self.assertEqual(meta["bytes"], f.stat().st_size, rel)
        for rel in ("site/data/index.html", "site/es/data/index.html",
                    "site/services/index.html"):
            self.assertNotIn("211 honestly", (ROOT / rel).read_text(), rel)
            self.assertNotIn("211 listados", (ROOT / rel).read_text(), rel)
        # alias changes: all, sorted, scrubbed, pagination fields
        alias = json.loads((ROOT / "site/api/changes.json").read_text())
        changes = json.loads((ROOT / "data/changes.json").read_text())
        self.assertEqual(alias["total"], len(changes))
        self.assertEqual(len(alias["changes"]), len(changes))
        self.assertEqual(alias["limit"], len(changes))
        self.assertEqual(alias["offset"], 0)
        self.assertIsNone(alias["next_offset"])
        self.assertRegex(alias["generated_at"], r"^\d{4}-\d{2}-\d{2}$")
        dates = [c["date"] for c in alias["changes"]]
        self.assertEqual(dates, sorted(dates, reverse=True))
        for c in alias["changes"]:
            self.assertIn("kind", c)
            self.assertIsInstance(c["historical"], bool)
            self.assertNotRegex(c["summary"],
                                r"^(add|update|set|remove|change|replace|correct)\b.*\b(free_tier|paid_from|check_url|notes|expires|card_required)\b")
        self.assertEqual(sum(c["historical"] for c in alias["changes"]),
                         sum(1 for c in changes if c.get("historical")))
        # dictionary + over_limit explicit null
        schema = (ROOT / "site/data/schema.md").read_text()
        for needle in ("over_limit_behavior", "generated_at",
                       "Changes dictionary", "historical"):
            self.assertIn(needle, schema)
        lite = json.loads((ROOT / "site/data/services-lite.json").read_text())
        self.assertTrue(all("over_limit_behavior" in s for s in lite))
        full = json.loads((ROOT / "site/data/services.json").read_text())
        self.assertTrue(all("over_limit_behavior" in s for s in full))
        # parquet present and not stale-shaped (magic + manifest hash;
        # row-level check when pyarrow is available locally)
        parquet = ROOT / "site/data/services.parquet"
        self.assertEqual(parquet.read_bytes()[:4], b"PAR1")
        try:
            import pyarrow.parquet as pq
        except ImportError:
            pq = None
        if pq is not None:
            rows = pq.read_table(parquet).to_pylist()
            by_id = {s["id"]: s for s in services}
            self.assertEqual(len(rows), len(services))
            for r in rows:
                s = by_id[r["id"]]
                for col in ("name", "category", "has_free_tier",
                            "card_required", "expires", "access_type",
                            "verified_at", "source_url"):
                    self.assertEqual(r[col], s.get(col), (r["id"], col))

    def test_api_historical_and_generated(self):
        out = node("""
import('./worker/src/agent-api.js').then(m => {
  const r = m.recentChanges({limit: 500});
  if (!r.results.every(c => typeof c.historical === 'boolean' && c.kind))
    throw new Error('historical/kind explicit');
  const hist = r.results.filter(c => c.historical);
  if (!hist.length) throw new Error('historical entries present');
  const stats = m.datasetStats();
  if (stats.historical_changes !== hist.length) throw new Error('stats historical');
  if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(stats.generated_at)) throw new Error('generated_at');
  const svc = m.getService('groq');
  if (!('over_limit_behavior' in svc)) throw new Error('over_limit key');
  console.log('ok');
}).catch(e => { console.error(e); process.exit(1); });""")
        self.assertIn("ok", out)

    def test_headers(self):
        headers = (ROOT / "site/_headers").read_text()
        for rule in ("/data/*.json", "/data/*.csv", "/data/*.md",
                     "/data/*.parquet", "/api/*.json"):
            m = re.search(re.escape(rule) + r"\n((?:  .*\n)+)", headers)
            self.assertIsNotNone(m, rule)
            self.assertIn("Access-Control-Allow-Origin: *", m.group(1), rule)
            self.assertIn("Cache-Control: public", m.group(1), rule)


class Cycle28GateMutation(unittest.TestCase):
    """Mutation tests: break a surface, the gate must name the check."""

    def setUp(self):
        # Mutations run on a tmp copy, never on served surfaces.
        import publish_gate, shutil, tempfile
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        shutil.copytree(ROOT / "site", root / "site")
        (root / "data").mkdir()
        for n in ("services.json", "changes.json", "review-queue.json"):
            shutil.copy2(ROOT / "data" / n, root / "data" / n)
        shutil.copy2(ROOT / "README.md", root / "README.md")
        self._root, self._gate = root, publish_gate
        self._orig_root = publish_gate.ROOT
        publish_gate.ROOT = root
    def tearDown(self):
        self._gate.ROOT = self._orig_root
        self._tmp.cleanup()
    def _gate_checks(self):
        return {c["name"]: c for c in self._gate.gate()["checks"]}

    def test_mutations_fail_gate(self):
        # 1. Served bytes drift from the manifest.
        target = self._root / "site/api/levels.json"
        original = target.read_bytes()
        try:
            target.write_bytes(original + b" ")
            checks = self._gate_checks()
            self.assertFalse(checks["manifest_all_served"]["ok"],
                             checks["manifest_all_served"])
        finally:
            target.write_bytes(original)
        # 2. Badge wildcard typo + broken srcset + slash-less fragment.
        page = self._root / "site/badge/index.html"
        original = page.read_bytes()
        try:
            page.write_bytes(original.replace(
                b"</body>",
                b"<img src='/badge/no-such-service-xyz.svg'>"
                b"<img srcset='/no-such-image-xyz.png 1x'>"
                b"<a href='/services#no-such-id-xyz'>x</a></body>"))
            checks = self._gate_checks()
            self.assertFalse(checks["internal_links_resolve"]["ok"],
                             checks["internal_links_resolve"])
            detail = checks["internal_links_resolve"]["detail"]
            self.assertIn("badge id not a service", detail)
        finally:
            page.write_bytes(original)
        # 3. Corrupt served JSON is a named load failure.
        target = self._root / "site/api/index.json"
        original = target.read_bytes()
        try:
            target.write_bytes(b"{not json")
            checks = self._gate_checks()
            self.assertFalse(checks["load_no_errors"]["ok"])
            self.assertIn("site/api/index.json",
                          checks["load_no_errors"]["detail"])
        finally:
            target.write_bytes(original)


class Cycle28MetaGuard(unittest.TestCase):
    def test_workflows(self):
        wf = {p.name: p.read_text()
              for p in (ROOT / ".github/workflows").glob("*.yml")}
        self.assertEqual(set(wf), {"federated-ci.yml", "huellas-shadow.yml",
                                   "weekly-check.yml"})
        for name, text in wf.items():
            self.assertIn("concurrency:", text, name)
            self.assertIn("permissions:", text, name)
            # every action pinned to a full SHA
            for ref in re.findall(r"uses:\s*(\S+)", text):
                self.assertRegex(ref, r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$",
                                 (name, ref))
        # Read-only workflows never persist checkout credentials;
        # weekly is the documented exception (its commit step pushes).
        for name in ("federated-ci.yml", "huellas-shadow.yml"):
            self.assertIn("persist-credentials: false", wf[name], name)
        self.assertIn("persist-credentials stays true ONLY here",
                      wf["weekly-check.yml"])
        self.assertIn("if-no-files-found: error", wf["huellas-shadow.yml"])
        self.assertIn("--refresh-manifest", wf["weekly-check.yml"])
        self.assertIn("--require-hashes -r .github/requirements-weekly.txt",
                      wf["weekly-check.yml"])
        self.assertIn("--require-hashes -r .github/requirements-weekly.txt",
                      wf["federated-ci.yml"])
        self.assertIn("actions/upload-artifact@", wf["federated-ci.yml"])
        self.assertIn("retention-days: 1", wf["federated-ci.yml"])
        self.assertIn("id: tests", wf["weekly-check.yml"])
        self.assertIn("steps.tests.outcome == 'success'", wf["weekly-check.yml"])
        self.assertIn("steps.gate.outcome == 'success'", wf["weekly-check.yml"])
        dep = (ROOT / ".github/dependabot.yml").read_text()
        self.assertIn("github-actions", dep)
        self.assertIn("package-ecosystem: pip", dep)
        req = (ROOT / ".github/requirements-weekly.txt").read_text()
        self.assertRegex(req, r"(?m)^pyarrow==\d+\.\d+\.\d+ \\$")
        self.assertGreaterEqual(req.count("--hash=sha256:"), 2)

    def test_cache_asset_v28(self):
        cache = re.search(r'CACHE_VERSION = "(\d+)"',
                          (ROOT / "worker/src/cache-proxy.js").read_text())
        asset = re.search(r'ASSET_VERSION = "(\d+)"',
                          (ROOT / "scripts/gen_pages.py").read_text())
        self.assertTrue(cache and asset and int(cache.group(1)) >= 28)
        self.assertEqual(cache.group(1), asset.group(1))
        for f in ("ia3_a", "ia3_b", "ia4b", "ideas2", "quarantine",
                  "response2_a", "response3_a", "response3_b",
                  "response_a", "system_improvements"):
            self.assertNotIn("?v=27", (ROOT / f"scripts/{f}.py").read_text(), f)


if __name__ == "__main__":
    unittest.main()
