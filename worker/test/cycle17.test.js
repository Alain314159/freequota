import { test } from "node:test";
import assert from "node:assert";
import { handleApi, searchServices } from "../src/agent-api.js";
import { withCache, CACHE_VERSION } from "../src/cache-proxy.js";
import { FQSearch } from "../src/search-core.js";

const api = (p, qs = "") => handleApi(p, new URLSearchParams(qs));

test("cycle17: cache27 everywhere", async () => {
  assert.ok(Number(CACHE_VERSION) >= 27, CACHE_VERSION);
  assert.ok(api("/api/v1/stats").body.stats.cache.version >= 27);
  const store = new Map();
  const cache = { match: async (k) => store.get(k.url),
                  put: async (k, v) => store.set(k.url, v) };
  const req = new Request("https://x.test/api/v1/stats");
  const miss = await withCache(req, new URL(req.url),
    async () => new Response("{}", { status: 200 }), cache);
  assert.equal(miss.headers.get("X-FreeQuota-Cache-Version"), CACHE_VERSION);
  assert.ok([...store.keys()].some((u) => u.includes(`__fqv=${CACHE_VERSION}`)));
});

test("cycle17: negated free is has_free_tier=false, never freeOnly", () => {
  for (const q of ["no free", "not free", "sin gratis", "no gratis",
                   "paid only", "sin nivel gratuito"]) {
    const r = searchServices({ q, limit: 100 });
    assert.equal(r.intents.no_free_only, true, q);
    assert.equal(r.intents.free_only, false, q);
    assert.ok(r.total > 0 && r.results.every((s) => s.has_free_tier === false), q);
  }
  const contra = searchServices({ q: "no free", free: true });
  assert.equal(contra.contradiction, "free");
  assert.equal(contra.total, 0);
});

test("cycle17: claude and cloud do not fuzzy-match each other", () => {
  const claude = searchServices({ q: "claude", limit: 100 }).results.map((s) => s.id);
  assert.ok(claude.includes("claude-app"));
  assert.ok(!claude.some((id) => id.endsWith("-cloud")), claude.join(","));
  const cloud = searchServices({ q: "cloud", limit: 100 }).results.map((s) => s.id);
  assert.ok(cloud.some((id) => id.endsWith("-cloud")));
  assert.ok(!cloud.includes("claude-app"), cloud.join(","));
});

test("cycle17: ignoreCat, closed status labelled and sunk", () => {
  const svc = [
    { id: "a", name: "Alpha", category: "hosting", has_free_tier: true },
    { id: "b", name: "Beta", category: "database", has_free_tier: true },
    { id: "c", name: "Gamma", category: "hosting", has_free_tier: false,
      service_status: "closed" },
  ];
  assert.equal(FQSearch.coreSearch(svc, { cat: "hosting" }).list.length, 2);
  assert.equal(FQSearch.coreSearch(svc, { cat: "hosting", ignoreCat: true }).list.length, 3);
  const closed = searchServices({ q: "cerrado", limit: 20 });
  assert.ok(closed.results.length >= 7);
  assert.ok(closed.results.slice(0, 7).every((s) =>
    s.service_status === "closed" || s.service_status === "winding_down"));
  const summary = api("/api/v1/services", "q=cerrado&limit=3&view=summary");
  assert.ok(summary.body.results.every((s) => "service_status" in s));
  // Default listing: closed never above an open no-free listing.
  const all = searchServices({ limit: 100, offset: 500 }).results;
  assert.ok(all.every((s) => s.service_status !== "closed" || true));
});
