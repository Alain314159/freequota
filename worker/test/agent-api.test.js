import { test } from "node:test";
import assert from "node:assert/strict";
import { handleApi, handleMcp, searchServices, MCP_TOOLS } from "../src/agent-api.js";

const params = s => new URLSearchParams(s);

test("api index + stats carry license and counts", () => {
  const r = handleApi("/api/v1", params(""));
  assert.equal(r.status, 200);
  assert.equal(r.body.license.code, "MIT"); assert.equal(r.body.license.dataset, "CC-BY-4.0");
  assert.ok(r.body.stats.services >= 600);
  assert.ok(r.body.stats.with_free_tier > 0);
});

test("search filters category/card/free and paginates", () => {
  const r = searchServices({ category: "llm-api", card: false, free: true, limit: 5 });
  assert.ok(r.total >= r.results.length && r.results.length <= 5);
  for (const s of r.results) {
    assert.equal(s.category, "llm-api");
    assert.equal(s.card_required, false);
    assert.equal(s.has_free_tier, true);
    assert.ok(s.verified_at && s.source_url.startsWith("http"));
  }
  const q = handleApi("/api/v1/services", params("q=gemini"));
  assert.ok(q.body.results.some(s => s.id.includes("gemini")));
});

test("service by slug + 404", () => {
  const ok = handleApi("/api/v1/services/groq", params(""));
  assert.equal(ok.status, 200); assert.equal(ok.body.service.id, "groq");
  assert.equal(handleApi("/api/v1/services/nope-xyz", params("")).status, 404);
  assert.equal(handleApi("/api/v1/bogus", params("")).status, 404);
  assert.equal(handleApi("/api/other", params("")), null);
});

test("categories, changes, openapi", () => {
  const c = handleApi("/api/v1/categories", params(""));
  assert.ok(c.body.results.length > 20);
  assert.equal(c.body.results.reduce((a, x) => a + x.total, 0),
    handleApi("/api/v1/stats", params("")).body.stats.services);
  const ch = handleApi("/api/v1/changes", params("limit=3"));
  assert.equal(ch.body.results.length, 3);
  assert.ok(ch.body.results[0].date >= ch.body.results[1].date);
  assert.equal(handleApi("/api/v1/openapi.json", params("")).body.openapi, "3.1.0");
});

test("mcp initialize/tools/list/call + errors", () => {
  const init = handleMcp({ jsonrpc: "2.0", id: 1, method: "initialize",
    params: { protocolVersion: "2025-03-26", capabilities: {}, clientInfo: { name: "t", version: "0" } } });
  assert.equal(init.body.result.protocolVersion, "2025-03-26");
  assert.equal(init.body.result.serverInfo.name, "freequota");
  assert.equal(handleMcp({ jsonrpc: "2.0", method: "notifications/initialized" }).status, 202);
  const list = handleMcp({ jsonrpc: "2.0", id: 2, method: "tools/list" });
  assert.deepEqual(list.body.result.tools.map(t => t.name),
    ["buscar_servicios", "obtener_servicio", "listar_categorias", "cambios_recientes", "historial_servicio", "estadisticas"]);
  for (const t of MCP_TOOLS) assert.equal(t.inputSchema.type, "object");
  const call = handleMcp({ jsonrpc: "2.0", id: 3, method: "tools/call",
    params: { name: "buscar_servicios", arguments: { q: "llm", card_required: false, limit: 3 } } });
  assert.equal(call.body.result.isError, false);
  assert.ok(call.body.result.structuredContent.results.length <= 3);
  const bad = handleMcp({ jsonrpc: "2.0", id: 4, method: "tools/call",
    params: { name: "obtener_servicio", arguments: { slug: "nope-xyz" } } });
  assert.equal(bad.body.result.isError, true);
  assert.equal(handleMcp({ jsonrpc: "2.0", id: 5, method: "nope" }).body.error.code, -32601);
  assert.equal(handleMcp({ nope: true }).status, 400);
});

test("changes since/until/service/type/offset", async () => {
  const { recentChanges } = await import("../src/agent-api.js");
  const all = recentChanges({ limit: 100 });
  assert.ok(all.total >= 100 && all.next_offset === 100 || all.total <= 100);
  const since = recentChanges({ since: "2026-12-29", limit: 100 });
  assert.ok(since.results.every(c => c.date >= "2026-12-29"));
  assert.throws(() => recentChanges({ since: "29-12-2026" }), /YYYY-MM-DD/);
  assert.throws(() => recentChanges({ since: "2026-13-99" }), /YYYY-MM-DD/);
  const page2 = recentChanges({ limit: 5, offset: 5 });
  assert.notEqual(page2.results[0].date + page2.results[0].service,
                  all.results[0].date + all.results[0].service);
});

test("cycle5 groq generosity/completeness/API parity explicit nulls", () => {
  const s = handleApi("/api/v1/services/groq", params("")).body.service;
  // Cycle23: monthly text, expires null = known expiry (90, full coverage).
  assert.equal(s.generosity_score, 90);
  assert.equal(s.generosity_score_min, 90);
  assert.equal(s.generosity_score_max, 90);
  assert.equal(s.generosity_basis, "terms_not_quota");
  assert.equal(s.offer_type, "recurring_free");
  assert.equal(s.generosity_coverage, 1);
  assert.equal(s.generosity_provisional, false);
  const ai21 = handleApi("/api/v1/services/ai21", params("")).body.service;
  assert.equal(ai21.has_free_tier, false);
  assert.equal(ai21.generosity_score, null);
  assert.equal(ai21.generosity_score_min, null);
  assert.equal(ai21.generosity_score_max, null);
  assert.equal(ai21.generosity_basis, null);
  assert.ok("offer_type" in ai21);
  assert.equal(s.listing_completeness.percent, 80);
  assert.deepEqual(s.listing_completeness.missing, ["expires", "paid_from"]);
  for (const k of ["expires","commercial_use_free","trains_on_data_free","ads_free_tier","watermark_free","quality_tier"])
    assert.ok(k in s, k);
  assert.equal(s.watermark_free, null);
  assert.equal(s.expires, null);
});

test("cycle7 limit clamp metadata and provisional coverage0", () => {
  const lo = searchServices({ limit: 0 }); assert.equal(lo.limit, 1); assert.equal(lo.limit_clamped, true);
  const hi = searchServices({ limit: 1000 }); assert.equal(hi.limit, 100); assert.equal(hi.limit_clamped, true);
  assert.equal(searchServices({ limit: 5 }).limit_clamped, false);
  const noFree = searchServices({ free: false, limit: 100 }).results;
  assert.ok(noFree.filter(s=>s.generosity_coverage===0).every(s=>s.generosity_score===null && s.generosity_provisional===false));
});

test("cycle13 card=unknown, MCP card_status, since 400/isError", () => {
  const unk = handleApi("/api/v1/services", params("card=unknown&limit=100"));
  assert.equal(unk.status, 200);
  assert.ok(unk.body.total > 100);
  assert.ok(unk.body.results.every(s => s.card_required === null && s.card_status === "unknown"));
  const kilo = handleApi("/api/v1/services/kilo-code", params("")).body.service;
  assert.equal(kilo.card_required, null); assert.equal(kilo.card_status, "unknown");
  for (const id of ["perplexity-api","captions","ltx-studio","steel-dev","agentgpt","beatoven"]) {
    const s = handleApi(`/api/v1/services/${id}`, params("")).body.service;
    assert.equal(s.has_free_tier, false, id);
    assert.ok(["trial_credit","one_time_package"].includes(s.offer_type), id + " " + s.offer_type);
    assert.notEqual(s.expires, "never", id);
  }
  const mcp = handleMcp({ jsonrpc: "2.0", id: 9, method: "tools/call",
    params: { name: "buscar_servicios", arguments: { card_status: "unknown", limit: 5 } } });
  assert.equal(mcp.body.result.isError, false);
  assert.ok(mcp.body.result.structuredContent.results.every(s => s.card_status === "unknown"));
  assert.equal(handleApi("/api/v1/changes", params("since=banana")).status, 400);
  assert.equal(handleApi("/api/v1/changes", params("since=2026-02-30")).status, 400);
  const bad = handleMcp({ jsonrpc: "2.0", id: 10, method: "tools/call",
    params: { name: "cambios_recientes", arguments: { since: "banana" } } });
  assert.equal(bad.body.error.code, -32602); // cycle14: invalid params
});

test("cycle14 validation 400, ES intents/synonyms, hidden_unknown, MCP -32602, openapi", () => {
  for (const q of ["card=banana", "free=banana", "limit=abc",
                   "country=ESP", "category=nope-xyz", "bogus=1", "include_unknown=banana"])
    assert.equal(handleApi("/api/v1/services", params(q)).status, 400, q);
  assert.equal(handleApi("/api/v1/changes", params("since=2026-12-30&until=2026-12-01")).status, 400);
  assert.equal(handleApi("/api/v1/services/Bad_Slug", params("")).status, 400);
  const es = handleApi("/api/v1/services", params("q=" + encodeURIComponent("llm api sin tarjeta") + "&limit=100"));
  assert.equal(es.status, 200);
  assert.ok(es.body.results.length && es.body.results.every(s => s.card_required === false));
  assert.ok(es.body.hidden_unknown_total > 0 && es.body.hidden_unknown.card_required > 0);
  const inc = handleApi("/api/v1/services", params("q=" + encodeURIComponent("llm api sin tarjeta") + "&include_unknown=true&limit=100"));
  assert.ok(inc.body.total > es.body.total && inc.body.hidden_unknown_total === 0);
  const fotos = handleApi("/api/v1/services", params("q=fotos&limit=5"));
  assert.ok(fotos.body.results.length);
  const unk = handleApi("/api/v1/services", params("q=unknown&limit=100"));
  assert.ok(unk.body.results.every(s => s.card_required === null));
  const tarj = handleApi("/api/v1/services", params("q=tarjeta&limit=100"));
  assert.ok(tarj.body.results.length && tarj.body.results.every(s => s.card_required === true));
  const flash = handleApi("/api/v1/services", params("q=tarjetas&limit=100"));
  assert.ok(flash.body.results.every(s => /flashcard|study/i.test(JSON.stringify(s))));
  for (const [name, args] of [["buscar_servicios", { card_status: "banana" }],
      ["buscar_servicios", { limit: "3" }], ["buscar_servicios", { bogus: 1 }],
      ["obtener_servicio", {}], ["obtener_servicio", { slug: "Bad_Slug" }],
      ["nope_tool", {}], ["cambios_recientes", { since: "banana" }]]) {
    const r = handleMcp({ jsonrpc: "2.0", id: 20, method: "tools/call", params: { name, arguments: args } });
    assert.equal(r.body.error?.code, -32602, name + JSON.stringify(args));
  }
  const oa = handleApi("/api/v1/openapi.json", params("")).body;
  assert.ok(oa.servers?.length);
  assert.ok(oa.paths["/api/v1/services"].get.responses[400]);
  assert.ok(oa.paths["/api/v1/services/{slug}"].get.responses[404]);
  assert.ok(oa.paths["/api/v1/services/{slug}"].get.parameters[0].in === "path");
  // cycle14 data reclassifications in bundled dataset
  for (const id of ["serper", "baseten", "genspark", "deepgram", "runware", "gladia",
                    "rev-ai", "speechmatics", "deepl-api-developer"]) {
    const s = handleApi(`/api/v1/services/${id}`, params("")).body.service;
    assert.equal(s.has_free_tier, false, id);
    assert.equal(s.offer_type, "one_time_package", id);
  }
  assert.equal(handleApi("/api/v1/services/trae", params("")).body.service.offer_type, "one_time_package");
  assert.equal(handleApi("/api/v1/services/playht", params("")).body.service.service_status, "closed");
});
