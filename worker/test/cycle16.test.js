import { test } from "node:test";
import assert from "node:assert";
import { handleApi, handleMcp, searchServices, getService,
  publicService, stripInternal } from "../src/agent-api.js";
import { withCache, CACHE_VERSION } from "../src/cache-proxy.js";
import { FQSearch } from "../src/search-core.js";
import worker from "../src/index.js";

const api = (p, qs = "") => handleApi(p, new URLSearchParams(qs));
const mcp = (args) => {
  const r = handleMcp({ jsonrpc: "2.0", id: 1, method: "tools/call",
    params: { name: "buscar_servicios", arguments: args } });
  return JSON.parse(r.body.result.content[0].text);
};

test("cycle16: no _* internal keys leave the API/MCP (no _idx)", () => {
  // Prime the search index so _idx exists on the bundled records.
  searchServices({ q: "llm", limit: 5 });
  for (const body of [api("/api/v1/services", "q=llm&limit=5").body,
                      api("/api/v1/services/groq").body,
                      api("/api/v1/services/groq/history").body,
                      api("/api/v1/changes", "limit=5").body,
                      mcp({ q: "llm", limit: 5 })]) {
    const text = JSON.stringify(body);
    assert.ok(!text.includes('"_idx"'), "no _idx in response");
    assert.ok(!/"_[a-z]/.test(text), "no _* keys in response");
  }
  assert.deepEqual(stripInternal({ a: 1, _idx: {}, _x: 2 }), { a: 1 });
  assert.ok(!("_idx" in publicService({ id: "x", _idx: {} })));
  assert.ok(getService("groq").page_url.endsWith("/services/groq/"));
});

test("cycle16: cache key versioned __fqv with version header", async () => {
  assert.ok(Number(CACHE_VERSION) >= 27, CACHE_VERSION);
  const store = new Map();
  const cache = {
    match: async (k) => store.get(k.url) || undefined,
    put: async (k, v) => store.set(k.url, v),
  };
  const req = new Request("https://x.test/api/v1/stats");
  const url = new URL(req.url);
  const produce = async () => new Response("{}", { status: 200 });
  const miss = await withCache(req, url, produce, cache);
  assert.equal(miss.headers.get("X-FreeQuota-Cache"), "MISS");
  assert.equal(miss.headers.get("X-FreeQuota-Cache-Version"), CACHE_VERSION);
  assert.ok([...store.keys()].some((u) => u.includes(`__fqv=${CACHE_VERSION}`)));
  const hit = await withCache(req, url, produce, cache);
  assert.equal(hit.headers.get("X-FreeQuota-Cache"), "HIT");
});

test("cycle16: country ISO shared — API 400, MCP aviso, core validator", () => {
  assert.equal(FQSearch.isIsoCountry("CU"), true);
  assert.equal(FQSearch.isIsoCountry("ZZ"), false);
  assert.equal(FQSearch.normalizeCountry(" es "), "ES");
  assert.equal(FQSearch.normalizeCountry("ZZ"), "");
  for (const bad of ["ZZ", "XX", "ESP", "C1", ""]) {
    if (!bad) continue;
    const r = api("/api/v1/services", "country=" + bad);
    assert.equal(r.status, 400, bad);
    assert.match(r.body.error, /ISO 3166-1/);
  }
  const ok = api("/api/v1/services", "country=CU&limit=1");
  assert.equal(ok.status, 200);
  // MCP parity (cycle18): non-ISO is invalid-params, same as REST 400.
  const badMcp = handleMcp({ jsonrpc: "2.0", id: 3, method: "tools/call",
    params: { name: "buscar_servicios", arguments: { country: "ZZ", limit: 1 } } });
  assert.equal(badMcp.body.error.code, -32602);
  const filtered = mcp({ country: "CU", limit: 1 });
  assert.ok(filtered.country_notice.includes("country=CU"));
  assert.ok(!filtered.warnings);
});

test("cycle16: view=summary compact, view invalid 400, stats cache", () => {
  const s = api("/api/v1/services", "q=llm&limit=3&view=summary");
  assert.equal(s.status, 200);
  assert.equal(s.body.view, "summary");
  for (const r of s.body.results) {
    assert.ok(r.id && r.page_url && "card_status" in r);
    assert.ok(!("notes" in r) && !("benchmark" in r), "summary is compact");
  }
  const full = api("/api/v1/services", "q=llm&limit=1");
  assert.equal(full.body.view, "full");
  assert.equal(api("/api/v1/services", "view=banana").status, 400);
  const stats = api("/api/v1/stats").body.stats;
  assert.ok(stats.cache.version >= 27);
  assert.equal(stats.cache.ttl_seconds, 3600);
  const spec = api("/api/v1/openapi.json").body;
  const params = spec.paths["/api/v1/services"].get.parameters.map((p) => p.name);
  assert.ok(params.includes("view") && params.includes("country"));
  const mcpSummary = mcp({ q: "llm", limit: 2, view: "summary" });
  assert.equal(mcpSummary.view, "summary");
  assert.ok(!("notes" in mcpSummary.results[0]));
});

test("cycle16: API response headers carry cache/dataset contract", async () => {
  const res = await worker.fetch(
    new Request("https://x.test/api/v1/stats"), {});
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("X-FreeQuota-Api-Version"), "v1");
  assert.equal(res.headers.get("X-FreeQuota-Cache-Version"), CACHE_VERSION);
  assert.ok(res.headers.get("X-FreeQuota-Dataset-Generated"));
  assert.match(res.headers.get("Cache-Control"), /stale-if-error=86400/);
  assert.match(res.headers.get("Access-Control-Expose-Headers"),
    /X-FreeQuota-Cache/);
  const err = await worker.fetch(
    new Request("https://x.test/api/v1/services?country=ZZ"), {});
  assert.equal(err.status, 400);
  assert.equal(err.headers.get("Cache-Control"), "no-store");
});
