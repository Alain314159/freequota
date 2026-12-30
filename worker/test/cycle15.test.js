import { test } from "node:test";
import assert from "node:assert";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { DatabaseSync } from "node:sqlite";
import { handleApi, handleMcp, searchServices } from "../src/agent-api.js";
import { withCache, CACHE_VERSION } from "../src/cache-proxy.js";
import worker from "../src/index.js";

const root = path.join(import.meta.dirname, "..", "..");
const require = createRequire(import.meta.url);

// --- shared search core: web vs API vs MCP parity corpus ---
const app = require(path.join(root, "site", "app.js"));
app.state.services = JSON.parse(
  fs.readFileSync(path.join(root, "site", "data", "services.json"), "utf8"));
app.state.loaded = true;
function webSearch(q) {
  Object.assign(app.state, {
    q, nocard: false, noexpire: false, free: "all", access: "all",
    cat: "all", use: "all", sort: "relevance", commercial: false,
    notrain: false, noads: false, nowatermark: false, stackOnly: false,
    sharedStack: null, stack: [], compare: [], card: "any", country: "",
    includeUnknown: false,
  });
  return app.searchServices();
}
const CORPUS = ["crear fotos", "quitar fondo", "estudiar",
  "estudiar inglés", "hacer app", "hacer una app", "no entrena",
  "que no entrene con mis datos", "sin entrenar", "sin tarjeta",
  "llm api gratis sin tarjeta", "tarjeta desconocida", "uso comercial",
  "imagenes sin marca de agua", "prueba gratuita", "nunca vence",
  "transcribir audio", "crear logo", "groq", "zzzqqq-no-such-service"];
test("cycle15 parity: API search = web search on the phrase corpus", () => {
  for (const q of CORPUS) {
    const web = webSearch(q);
    const api = searchServices({ q, limit: 100 });
    assert.equal(api.total, web.list.length, q + " total");
    assert.deepEqual(api.results.map(r => r.id),
      web.list.slice(0, 100).map(s => s.id), q + " order");
    assert.deepEqual(api.hidden_unknown, web.hiddenUnknown, q + " hidden");
    assert.equal(api.hidden_unknown_total, web.hiddenUnknownTotal, q);
    const mcp = handleMcp({ jsonrpc: "2.0", id: 1, method: "tools/call",
      params: { name: "buscar_servicios", arguments: { q, limit: 100 } } });
    const data = JSON.parse(mcp.body.result.content[0].text);
    assert.equal(data.total, web.list.length, q + " mcp total");
    assert.deepEqual(data.results.map(r => r.id),
      web.list.slice(0, 100).map(s => s.id), q + " mcp order");
  }
});
test("cycle15 parity: worker search core mirrors site search core", () => {
  const site = fs.readFileSync(path.join(root, "site", "search-core.js"), "utf8");
  const mirror = fs.readFileSync(
    path.join(root, "worker", "src", "search-core.js"), "utf8");
  assert.ok(mirror.includes(site), "run scripts/sync_search_core.py");
});
test("cycle15: duplicate API parameter is a 400 on every endpoint", () => {
  for (const [p, qs] of [["/api/v1/services", "limit=1&limit=2"],
      ["/api/v1/services", "q=a&q=b"], ["/api/v1/changes", "limit=1&limit=1"],
      ["/api/v1/stats", "x=1&x=2"], ["/api/v1/categories", "x=1&x=2"],
      ["/api/v1/services/groq", "x=1&x=2"]]) {
    const r = handleApi(p, new URLSearchParams(qs));
    assert.equal(r.status, 400, p + "?" + qs);
    assert.match(r.body.error, /duplicate parameter/);
  }
  assert.equal(handleApi("/api/v1/services",
    new URLSearchParams("limit=2")).status, 200);
});
test("cycle15: API cache key is versioned __fqv", async () => {
  const store = new Map();
  const cache = { match: async k => store.get(k.url)?.clone(),
    put: async (k, v) => store.set(k.url, v) };
  await withCache(new Request("https://x/api/v1/services?q=fotos"),
    new URL("https://x/api/v1/services?q=fotos"),
    async () => new Response("{}"), cache);
  assert.ok([...store.keys()].some(u => u.includes(`__fqv=${CACHE_VERSION}`)),
    [...store.keys()].join(","));
});

// --- routing: unknown 404, wrong method 405 + Allow, badge rules ---
function makeDb() {
  const sqlite = new DatabaseSync(":memory:");
  const wrap = (sql, args = []) => ({
    bind: (...a) => wrap(sql, a),
    first: async () => sqlite.prepare(sql).get(...args) ?? null,
    all: async () => ({ results: sqlite.prepare(sql).all(...args) }),
    run: async () => {
      const r = sqlite.prepare(sql).run(...args);
      return { meta: { changes: Number(r.changes),
        last_row_id: Number(r.lastInsertRowid) } };
    },
  });
  return { sqlite, prepare: sql => wrap(sql) };
}
test("cycle15 routing: unknown 404, method 405 with Allow", async () => {
  const env = { DB: makeDb(), ANALYTICS_SALT: "t" };
  const call = (p, method = "GET") =>
    worker.fetch(new Request("https://w" + p, { method }), env);
  assert.equal((await call("/nope")).status, 404);
  assert.equal((await call("/api/nope")).status, 404);
  assert.equal((await call("/api/v2/services")).status, 404);
  assert.equal((await call("/")).status, 200);
  for (const [p, method, allow] of [["/mcp", "GET", "POST"],
      ["/api/v1/services", "POST", "GET, HEAD"],
      ["/api/pledge", "GET", "POST"],
      ["/api/newsletter/subscribe", "GET", "POST"],
      ["/api/stats", "DELETE", "GET, HEAD"],
      ["/badge/groq.svg", "POST", "GET, HEAD"]]) {
    const r = await call(p, method);
    assert.equal(r.status, 405, p + " " + method);
    assert.equal(r.headers.get("Allow"), allow, p);
    assert.equal(r.headers.get("Cache-Control"), "no-store", p);
  }
});
test("cycle15 badge: malformed/unknown 404 SVG no-store, HEAD, no count", async () => {
  const env = { DB: makeDb(), ANALYTICS_SALT: "t" };
  const call = (p, method = "GET") =>
    worker.fetch(new Request("https://w" + p, { method }), env);
  for (const p of ["/badge/NOPE.svg", "/badge/no_such.svg", "/badge/groq",
      "/badge/groq.png", "/badge/a/b.svg", "/badge/.svg",
      "/badge/no-such-service.svg"]) {
    const r = await call(p);
    assert.equal(r.status, 404, p);
    assert.match(r.headers.get("Content-Type"), /image\/svg\+xml/, p);
    assert.equal(r.headers.get("Cache-Control"), "no-store", p);
    assert.match(await r.text(), /<svg/, p);
  }
  const head = await call("/badge/groq.svg", "HEAD");
  assert.equal(head.status, 200);
  assert.equal(await head.text(), "");
  const headBad = await call("/badge/no-such-service.svg", "HEAD");
  assert.equal(headBad.status, 404);
  assert.equal(headBad.headers.get("Cache-Control"), "no-store");
  assert.equal(await headBad.text(), "");
  // Only the known-service GET below counts as a badge fetch.
  assert.equal((await call("/badge/groq.svg")).status, 200);
  const stats = await (await call("/api/stats")).json();
  assert.equal(stats.totals.badge_fetch, 1);
});
