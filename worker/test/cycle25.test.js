import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { FQSearch } from "../src/search-core.js";
import { handleApi, handleMcp, datasetStats, searchServices } from "../src/agent-api.js";
import { CACHE_VERSION } from "../src/cache-proxy.js";

const root = new URL("../../", import.meta.url);
const full = JSON.parse(fs.readFileSync(new URL("site/data/services.json", root)));
const q = (x, opts = {}) => FQSearch.coreSearch(full, { q: x, ...opts });

test("cycle25 train intents EN/ES are hard filters", () => {
  for (const query of ["does not train", "never trains", "not train",
                       "no entrena con datos"]) {
    const r = q(query);
    assert.ok(r.list.length > 0, query);
    assert.ok(r.list.every(s => s.trains_on_data_free === false), query);
  }
  const pos = q("entrena con datos");
  assert.ok(pos.list.length > 0);
  assert.ok(pos.list.every(s => s.trains_on_data_free === true));
});

test("cycle25 ES searches that returned 0 / flooded", () => {
  assert.ok(q("sin registrarse").list.length > 0);
  assert.deepEqual(q("sin registrarse").list.map(s => s.id),
                   q("sin registro").list.map(s => s.id));
  assert.ok(q("autohospedado").list.length > 0);
  assert.deepEqual(q("autohospedado").list.map(s => s.id),
                   q("self-hosted").list.map(s => s.id));
  assert.ok(q("en español").list.length > 0);
  const sites = q("create websites");
  assert.ok(sites.list.length > 0 && sites.list.length < 100,
            `create websites flooded: ${sites.list.length}`);
});

test("cycle25 never-expires excludes monthly-reset bonus (Exa)", () => {
  const r = q("never expires");
  assert.ok(!r.list.some(s => s.id === "exa"));
  assert.ok(r.list.every(s => !/reset|bonus|monthly/i.test(s.expires || "") ||
                              !/^never/i.test(s.expires || "")));
});

test("cycle25 API free partition + offer_type reaches the neither set", () => {
  const stats = datasetStats();
  const p = stats.free_partition;
  assert.equal(p.free_true_real_free + p.free_false_no_free_tier +
               p.neither_finite_or_winding, stats.services);
  assert.ok(p.neither_finite_or_winding > 0);
  assert.equal(searchServices({ free: true, limit: 1 }).total,
               p.free_true_real_free);
  assert.equal(searchServices({ free: false, limit: 1 }).total,
               p.free_false_no_free_tier);
  const finite = searchServices({ offerType: "finite_free", limit: 100 });
  assert.equal(finite.total, stats.finite_free);
  assert.ok(finite.results.every(s => s.offer_type === "finite_free"));
  assert.match(finite.free_semantics, /not complements/);
  const bad = handleApi("/api/v1/services",
                        new URLSearchParams("offer_type=bogus"));
  assert.equal(bad.status, 400);
  const ok = handleApi("/api/v1/services",
                       new URLSearchParams("offer_type=trial_credit&limit=1"));
  assert.equal(ok.status, 200);
  assert.equal(ok.body.results[0].offer_type, "trial_credit");
});

test("cycle25 MCP offer_type + cache27 + ES UI strings", () => {
  assert.ok(Number(CACHE_VERSION) >= 27, CACHE_VERSION); // pattern: cycles bump it
  const out = handleMcp({ jsonrpc: "2.0", id: 1, method: "tools/call",
    params: { name: "buscar_servicios",
              arguments: { offer_type: "finite_free", limit: 5 } } });
  const data = JSON.parse(out.body.result.content[0].text);
  assert.ok(data.results.every(s => s.offer_type === "finite_free"));
  const app = fs.readFileSync(new URL("site/app.js", root), "utf8");
  assert.match(app, /Comparar lado a lado/);
  assert.match(app, /Mi Stack está lleno/);
  assert.match(app, /toggleStackInfo/);
  const claim = fs.readFileSync(new URL("site/es/claim/index.html", root), "utf8");
  assert.match(claim, /reclamada por el propietario/);
  assert.doesNotMatch(claim, /Owner token \(shown once/);
  const sponsor = fs.readFileSync(new URL("site/es/sponsor/index.html", root), "utf8");
  assert.match(sponsor, /60 días en total por 29 USDT/);
  assert.match(sponsor, /hasta 90 días en total/);
});
