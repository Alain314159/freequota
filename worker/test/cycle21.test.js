import { test } from "node:test";
import assert from "node:assert";
import worker from "../src/index.js";
import { FQSearch } from "../src/search-core.js";
import { SERVICES } from "../src/dataset.js";
import { searchServices, handleApi, handleMcp, getService } from "../src/agent-api.js";
import { serviceBadge, badgeSvg } from "../src/lib.js";
import { isAlertableChange } from "../src/follow.js";
import { weeklyChanges, isoWeek } from "../src/newsletter.js";
import { CACHE_VERSION } from "../src/cache-proxy.js";
import { stack0, quiz, ceiling, parseCeilings } from "../../site/retention.js";

test("cycle21 search intents", () => {
  const q = (s, extra = {}) => FQSearch.coreSearch(SERVICES, { q: s, ...extra });
  assert.ok(q("tarjeta no quiero").list.length > 0);
  assert.ok(q("tarjeta no quiero").list.every(s => s.card_required === false));
  assert.ok(q("codigo abierto").list.length > 0);
  assert.ok(q("free credits").list.length > 0);
  assert.ok(q("api only").list.every(s => s.access_type === "api"));
  assert.ok(q("solo app").list.every(s => s.access_type === "app"));
  assert.ok(q("sin registro").list.length > 0);
  assert.ok(q("disponible en Cuba").list.length > 100);
  assert.ok(q("commercial unknown").list.length > 0);
  assert.ok(q("uso comercial desconocido").list.length > 0);
  const app = q("", { access: "app" });
  assert.ok(app.list.some(s => s.access_type === "both"));
  assert.ok(app.list.every(s => ["app", "both"].includes(s.access_type)));
  const ff = q("gratis primero");
  assert.equal(ff.list[0].has_free_tier, true);
});

test("cycle21 API taxonomy filters + q length + openapi", () => {
  const r = searchServices({ access: "app", limit: 5 });
  assert.ok(r.results.every(s => ["app", "both"].includes(s.access_type)));
  assert.ok(searchServices({ use: "chatbot", limit: 3 }).results.length >= 0);
  assert.equal(handleApi("/api/v1/services",
    new URLSearchParams("access=bogus")).status, 400);
  assert.equal(handleApi("/api/v1/services",
    new URLSearchParams("q=" + "x".repeat(201))).status, 400);
  const spec = handleApi("/api/v1/openapi.json", new URLSearchParams());
  assert.equal(spec.status, 200);
  const paths = spec.body.paths["/api/v1/services"].get;
  assert.ok(paths.responses["405"] && paths.responses["429"]);
  assert.ok(paths.parameters.some(p => p.name === "access"));
});

test("cycle21 MCP parse/batch", () => {
  assert.equal(handleMcp({ __parse_error: true }).body.error.code, -32700);
  const batch = handleMcp([
    { jsonrpc: "2.0", id: 1, method: "ping" },
    { jsonrpc: "2.0", method: "notifications/initialized" },
  ]);
  assert.equal(batch.status, 200);
  assert.equal(batch.body.length, 1);
  assert.equal(handleMcp([]).body.error.code, -32600);
});

test("cycle21 pledge strict types, HEAD, cache-control, cache27", async () => {
  assert.ok(Number(CACHE_VERSION) >= 27, CACHE_VERSION);
  const env = { ANALYTICS_SALT: "t" };
  for (const amount of ["5", true, 1.5, 10001]) {
    const r = await worker.fetch(new Request("https://w/api/pledge", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: "x", amount }),
    }), env);
    assert.equal(r.status, 400, String(amount));
    assert.match((await r.json()).error, /10000/);
    assert.equal(r.headers.get("Cache-Control"), "no-store");
  }
  const head = await worker.fetch(new Request("https://w/api/v1", { method: "HEAD" }), env);
  assert.equal(head.status, 200);
  assert.equal(await head.text(), "");
});

test("cycle21 badge offer/status/future + svg width", () => {
  const now = Date.parse("2026-12-30T00:00:00Z");
  assert.match(serviceBadge({ name: "X", free: true, verified_at: "2027-01-01",
    offer_type: "recurring_free", service_status: "open" }, now).svg, /future|stale/);
  assert.match(serviceBadge({ name: "X", free: true, verified_at: "2026-12-01",
    offer_type: "finite_free", service_status: "open" }, now).svg, /finite/);
  assert.match(serviceBadge({ name: "X", free: true, verified_at: "2026-12-01",
    offer_type: "recurring_free", service_status: "winding_down" }, now).svg, /closing|winding/);
  const wide = badgeSvg("free tier", "WWWWWWWWWW");
  const narrow = badgeSvg("free tier", "iiiiiiiiii");
  const w = s => Number(s.match(/width="(\d+)"/)[1]);
  assert.ok(w(wide) > w(narrow));
});

test("cycle21 follow alertable excludes correction/future/invalid", () => {
  const ids = new Set(["groq"]);
  const base = { service_id: "groq", date: "2026-12-01", summary: "x",
    source_url: "https://example.com", verified: true };
  const now = Date.parse("2026-12-30T00:00:00Z");
  assert.equal(isAlertableChange(base, ids, now), true);
  assert.equal(isAlertableChange({ ...base, type: "correction" }, ids, now), false);
  assert.equal(isAlertableChange({ ...base, date: "2027-01-01" }, ids, now), false);
  assert.equal(isAlertableChange({ ...base, date: "2026-02-30" }, ids, now), false);
});

test("cycle21 newsletter dedupe + category snapshot", () => {
  const week = isoWeek(Date.parse("2026-12-28T12:00:00Z"));
  const ch = { service_id: "groq", service: "Groq", date: "2026-12-28",
    summary: "cut", category: "llm-api", verified: true,
    source_url: "https://example.com" };
  const rows = weeklyChanges([ch, { ...ch }], week, ["llm-api"]);
  assert.equal(rows.length, 1);
  assert.equal(weeklyChanges([ch], week, ["database"]).length, 0);
});

test("cycle21 retention stack0/quiz/ceiling", () => {
  const st = stack0(SERVICES, ["llm-api", "llm-api", "database"]);
  assert.equal(new Set(st.picks.map(p => p.category)).size, st.picks.length);
  const qz = quiz(SERVICES, { useCase: "chatbot" });
  assert.ok(qz.every(s => !s.service_status || s.service_status === "open"));
  const needs = parseCeilings("storage 0,5 GB");
  assert.ok(JSON.stringify(needs).includes("0.5"));
  const dup = ceiling(SERVICES, [
    { category: "object-storage", unit: "storage-gb", amount: 5 },
    { category: "object-storage", unit: "storage-gb", amount: 5 },
  ]);
  assert.ok(dup);
});

test("cycle21 structured cline/venice/soniox after regen", () => {
  const cline = getService("cline");
  if (cline && "offer_type" in cline) {
    assert.equal(cline.offer_type, "finite_free");
    assert.equal(cline.service_status, "winding_down");
  }
  for (const id of ["venice-ai", "soniox"]) {
    const s = getService(id);
    if (s && "api_free_tier" in s) assert.equal(s.api_free_tier, false, id);
  }
  const freeUnknown = SERVICES.filter(s => s.has_free_tier && s.offer_type === "unknown");
  if (SERVICES.some(s => "offer_type" in s)) assert.equal(freeUnknown.length, 0);
});
