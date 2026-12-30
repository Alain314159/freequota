import { test } from "node:test";
import assert from "node:assert";
import { FQSearch } from "../src/search-core.js";
import { SERVICES } from "../src/dataset.js";
import { searchServices, recentChanges, handleMcp } from "../src/agent-api.js";
import { CACHE_VERSION } from "../src/cache-proxy.js";
import { stack0, quiz, ceiling, parseCeilings, isSustainableFree } from "../../site/retention.js";
import fs from "node:fs";

const q = (s, extra = {}) => FQSearch.coreSearch(SERVICES, { q: s, ...extra });
const byId = (id) => SERVICES.find((s) => s.id === id);

test("cycle22 neutral postposed, union, bare decision nouns", () => {
  for (const s of ["tarjeta no importa", "no importa la tarjeta",
      "anuncios no importa", "card does not matter"])
    assert.equal(q(s).list.length, SERVICES.length, s);
  const union = q("fotos o videos");
  assert.ok(union.list.length > q("fotos videos").list.length);
  assert.ok(q("anuncios").list.length < 50);
  assert.ok(q("anuncios").list.every((s) => s.ads_free_tier === true));
  assert.ok(q("watermark").list.every((s) => s.watermark_free === true));
  assert.ok(q("card").list.every((s) => s.card_required === true));
  assert.ok(q("creditos").list.length < SERVICES.length / 2);
  assert.ok(!q("creditos").list.some((s) => s.id === "azure-ai-speech" &&
    s.card_required === true && !/credit/i.test(s.free_tier || "")));
});

test("cycle22 taxonomy, exact slug, relevance, versions", () => {
  assert.equal(q("planner-5d").list[0].id, "planner-5d");
  assert.equal(q("planner-5d").list.length, 1);
  assert.ok(q("support").list.every((s) =>
    s.category === "support" || (s.use_cases || []).includes("support")));
  assert.equal(q("support").list[0].category, "ai-support");
  assert.ok(q("database").list.every((s) =>
    s.category === "database" || (s.use_cases || []).includes("database")));
  assert.ok(["ai-app", "llm-api"].includes(q("chat ia").list[0].category));
  assert.ok(q("podcast").list.length <= 12);
  assert.equal(q("soporte").list[0].category, "ai-support");
  const v = q("claude 3.5");
  assert.ok(v.list.length && v.rescued);
  assert.ok(q("gpt-4o").list.length);
  assert.equal(FQSearch.categoryLabel("database"), "Databases");
  assert.equal(FQSearch.categoryLabel("database", "es"), "Bases de datos");
  for (const c of new Set(SERVICES.map((s) => s.category))) {
    assert.ok(FQSearch.CATEGORY_LABELS_EN[c], c);
    assert.ok(FQSearch.CATEGORY_LABELS_ES[c], c);
  }
  for (const u of new Set(SERVICES.flatMap((s) => s.use_cases || []))) {
    assert.ok(FQSearch.USE_LABELS_EN[u], u);
    assert.ok(FQSearch.USE_LABELS_ES[u], u);
  }
});

test("cycle22 card false, unknown contradiction, country, free api, sort, trial negation", () => {
  assert.ok(q("", { card: "false" }).list.every((s) => s.card_required === false));
  assert.equal(q("uso comercial desconocido", { commercial: true }).contradiction,
    "commercial");
  assert.deepEqual(q("uso comercial desconocido", { commercial: true }).list, []);
  assert.ok(q("disponible en espana").parsed.countries.includes("ES"));
  assert.ok(q("cuba", { country: "US" }).list.every((s) =>
    !(s.excluded_countries || []).includes("CU") &&
    !(s.excluded_countries || []).includes("US")));
  assert.ok(q("free api").list.every((s) => s.api_free_tier !== false));
  const sorted = q("", { sort: "free" }).list;
  const lastFree = sorted.map((s, i) => [s, i])
    .filter(([s]) => s.has_free_tier && s.service_status === "open").at(-1)[1];
  assert.ok(sorted.slice(lastFree + 1).every((s) =>
    !s.has_free_tier || s.service_status !== "open"));
  for (const s of ["prueba no quiero", "no quiero prueba", "trial no"])
    assert.ok(q(s).list.every((x) => !(x.has_free_tier === false &&
      FQSearch.isTrialOffer(x))), s);
});

test("cycle22 ceiling/quiz/stack0/sustainable", () => {
  const or = parseCeilings(byId("openrouter-free").free_tier)
    .filter((c) => c.unit === "requests-day");
  assert.equal(Math.max(...or.map((c) => c.amount)), 50);
  const dc = parseCeilings(byId("datocms").free_tier);
  assert.ok(dc.some((c) => c.unit === "requests-month" && c.amount === 100000));
  assert.deepEqual(parseCeilings(
    "5 GB storage each, 10 GB per repository, 2 GB file uploads"),
    []);
  assert.ok(!quiz(SERVICES, { accessType: "api", limit: 100 })
    .some((x) => x.service.api_free_tier === false));
  for (const id of ["durable", "mixedbread", "amazon-polly", "kits-ai",
      "newsapi-org"])
    assert.equal(isSustainableFree(byId(id)), false, id);
  for (const id of ["roomote", "undetectable-ai"])
    assert.equal(isSustainableFree(byId(id)), true, id);
  assert.ok(!stack0(SERVICES, ["ai-audio", "ai-data"]).picks
    .some((p) => ["kits-ai", "newsapi-org"].includes(p.service.id)));
  assert.ok(ceiling(SERVICES,
    [{ category: "cms", unit: "requests-month", amount: 50000 }])
    .results[0].status === "covered");
});

test("cycle22 API offset_clamped/intents, MCP id, cache22", () => {
  assert.equal(CACHE_VERSION, "23");
  const r = searchServices({ q: "cuba", offset: -5, limit: 5 });
  assert.equal(r.offset, 0);
  assert.equal(r.offset_clamped, true);
  assert.ok(r.intents.country.includes("CU"));
  assert.equal(recentChanges({ offset: 999999 }).offset_clamped, true);
  assert.equal(handleMcp({ jsonrpc: "2.0", id: null, method: "ping" })
    .body.error.code, -32600);
  assert.equal(handleMcp({ jsonrpc: "2.0", method: "ping" }).status, 202);
  assert.equal(handleMcp({ jsonrpc: "2.0", id: true, method: "ping" })
    .body.error.code, -32600);
});

test("cycle22 app chips/focus/catAll/ES + account/newsletter guards", () => {
  const app = fs.readFileSync(new URL("../../site/app.js", import.meta.url), "utf8");
  assert.ok(!app.includes("noRescue: true")); // cycle23: category map counts rescue
  assert.ok(app.includes('set("cats"'));
  assert.ok(app.includes("data-cat-all"));
  assert.ok(app.includes("sin tarjeta"));
  assert.ok(app.includes("_searchCache"));
  const account = fs.readFileSync(
    new URL("../src/account.js", import.meta.url), "utf8");
  assert.ok(!account.includes("UPDATE account_tokens SET pending_favorites"));
  assert.ok(account.includes("removed_unknown:favs(a).length"));
  const news = fs.readFileSync(
    new URL("../src/newsletter.js", import.meta.url), "utf8");
  assert.ok(news.includes("back = 8; back >= 1"));
});
