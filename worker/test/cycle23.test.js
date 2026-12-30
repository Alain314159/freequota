import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { FQSearch } from "../src/search-core.js";
import { handleApi, handleMcp, datasetStats, recentChanges, MCP_BATCH_MAX } from "../src/agent-api.js";
import { CACHE_VERSION } from "../src/cache-proxy.js";
import { serviceBadge, validateSponsorCopy, sponsorGuarantee } from "../src/lib.js";
import { acceptableDomains, completeness, claimState } from "../src/claim.js";
import { badgeVerifyRecord } from "../src/trust.js";

const root = new URL("../../", import.meta.url);
const full = JSON.parse(fs.readFileSync(new URL("site/data/services.json", root)));
const lite = JSON.parse(fs.readFileSync(new URL("site/data/services-lite.json", root)));
const q = (x, opts = {}, data = full) => FQSearch.coreSearch(data, { q: x, ...opts });

test("cycle23 taxonomy+intent monotonicity, ES labels", () => {
  for (const [base, withIntent] of [["database", "database sin tarjeta"],
      ["chat", "chat sin tarjeta"], ["bases de datos", "bases de datos gratis"],
      ["edición de imágenes con ia", "edición de imágenes con ia sin tarjeta"]]) {
    const a = new Set(q(base).list.map(s => s.id));
    assert.ok(q(withIntent).list.every(s => a.has(s.id)), withIntent);
    assert.ok(q(withIntent).list.length <= a.size, withIntent);
  }
  assert.equal(q("bases de datos").parsed.taxonomy, "database");
  assert.ok(q("comercio electrónico").list.length > 0);
  assert.ok(q("citas y horarios").list.length >= 2);
  assert.ok(q("gestión de secretos").list.length >= 2);
  assert.ok(q("ventas").list.length < 30, "ventas does not flood marketing");
});

test("cycle23 country negation/order/the, union sort, contradiction, api/app", () => {
  assert.deepEqual(q("no disponible en cuba").parsed.excludedCountries, ["CU"]);
  assert.ok(q("no disponible en cuba").list.every(s => (s.excluded_countries || []).includes("CU")));
  assert.deepEqual(q("cuba no").parsed.excludedCountries, ["CU"]);
  assert.equal(q("in the united states").parsed.country, "US");
  assert.equal(q("en los estados unidos").parsed.country, "US");
  const a = q("fotos o videos", { sort: "name" }).list.map(s => s.id);
  const b = q("videos o fotos", { sort: "name" }).list.map(s => s.id);
  assert.deepEqual(a, b);
  assert.equal(q("gratis de pago").contradiction, "free");
  assert.equal(q("gratis de pago").list.length, 0);
  assert.ok(q("api").list.every(s => ["api", "both"].includes(s.access_type)));
  assert.ok(q("app").list.every(s => ["app", "both"].includes(s.access_type)));
});

test("cycle23 lite vs full parity", () => {
  for (const x of ["disponible en cuba", "no disponible en cuba", "api gratis",
      "database sin tarjeta", "gratis", "sin cerrar", "edición de imágenes con ia"]) {
    assert.deepEqual(q(x, {}, lite).list.map(s => s.id),
      q(x).list.map(s => s.id), x);
  }
});

test("cycle23 MCP null params/arguments, batch cap; API unknown params; real free", () => {
  assert.equal(handleMcp({ jsonrpc: "2.0", id: 1, method: "initialize", params: null }).body.error.code, -32602);
  assert.equal(handleMcp({ jsonrpc: "2.0", id: 2, method: "tools/call",
    params: { name: "estadisticas", arguments: null } }).body.error.code, -32602);
  assert.equal(handleMcp(Array.from({ length: MCP_BATCH_MAX + 1 },
    (_, i) => ({ jsonrpc: "2.0", id: i, method: "ping" }))).status, 400);
  for (const p of ["/api/v1", "/api/v1/stats", "/api/v1/categories",
      "/api/v1/openapi.json", "/api/v1/services/groq",
      "/api/v1/services/groq/history"])
    assert.equal(handleApi(p, new URLSearchParams("bogus=1")).status, 400, p);
  const st = datasetStats();
  assert.ok(st.with_real_free_tier < st.with_free_tier);
  assert.ok(st.cache.version >= 27);
  assert.ok(Number(CACHE_VERSION) >= 27, CACHE_VERSION);
  assert.equal(recentChanges({ limit: 500 }).results.length, st.changes_tracked);
});

test("cycle23 badge closed>stale, generic unknown, claim generic/future", async () => {
  const closed = serviceBadge({ name: "X", free: true, verified_at: "2020-01-01", service_status: "closed" });
  assert.ok(closed.svg.includes("closed"));
  const idx = fs.readFileSync(new URL("worker/src/index.js", root), "utf8");
  assert.ok(idx.includes('"free-tier-unknown"'));
  const rec = await badgeVerifyRecord("free-tier-verified");
  assert.equal(rec.record.generic, true);
  assert.equal(rec.record.has_free_tier, null);
  const domains = acceptableDomains({ url: "https://github.com/foo/bar", source_url: "https://docs.example.com/pricing" });
  assert.ok(!domains.includes("github.com") || domains.includes("github.com") && !domains.includes("google.com"));
  assert.ok(!acceptableDomains({ url: "https://x.github.io/app", source_url: "https://github.com/x/y" }).includes("github.com"));
  const future = { tagline: "t", category: "c", free_tier: "f", card_required: false,
    expires: "never", paid_from: "$1", url: "https://a.example", source_url: "https://a.example",
    access_type: "api", verified_at: "2999-01-01", has_free_tier: true };
  assert.ok(completeness(future).missing.includes("verified_at_fresh"));
  assert.equal(claimState({ status: "verified", verified_at: Date.now() + 30 * 86400e3, created_at: 0 }), "stale");
});

test("cycle23 sponsor logo same-origin, guarantee scope, app/retention guards", () => {
  assert.equal(validateSponsorCopy({ name: "Acme", tagline: "Tools", link: "https://acme.example",
    logo_url: "https://evil.example/logo.png" }).ok, false);
  assert.equal(validateSponsorCopy({ name: "Acme", tagline: "Tools", link: "https://acme.example",
    logo_url: "/sponsors/acme.png" }).ok, true);
  assert.equal(sponsorGuarantee({ step: "category_sponsor", guarantee_target: 50 }, 0, Date.now()).scope,
    "category_card_clicks");
  const app = fs.readFileSync(new URL("site/app.js", root), "utf8");
  assert.ok(app.includes("Watermark on free tier") && app.includes("Known excluded"));
  assert.ok(app.includes("compareTruncated"));
  assert.ok(!app.includes("noRescue: true"));
  const ret = fs.readFileSync(new URL("site/retention.js", root), "utf8");
  assert.ok(ret.includes("app-only free tier: no free API tier"));
  assert.ok(ret.includes("localStorage.removeItem(LS_STACK)"));
  const acct = fs.readFileSync(new URL("worker/src/account.js", root), "utf8");
  assert.ok(acct.includes('"/es"') && acct.includes("throttled") && acct.includes("real_free_count"));
  const news = fs.readFileSync(new URL("worker/src/newsletter.js", root), "utf8");
  assert.ok(news.includes("back = 2; back >= 1"));
});
