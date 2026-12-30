import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import worker from "../src/index.js";
import { FQSearch } from "../src/search-core.js";
import { handleMcp, categories, datasetStats, openApi, scrubChangeSummary } from "../src/agent-api.js";
import { CACHE_VERSION } from "../src/cache-proxy.js";
import { sponsorGuarantee } from "../src/lib.js";
import { CARD_STEPS } from "../src/sponsor-steps.js";
import { badgeVerifyRecord } from "../src/trust.js";

const root = new URL("../../", import.meta.url);
const full = JSON.parse(fs.readFileSync(new URL("site/data/services.json", root)));
const q = (x, opts = {}) => FQSearch.coreSearch(full, { q: x, ...opts });
const ids = (x, opts) => q(x, opts).list.map(s => s.id);

test("cycle24 router: claim email-confirm POST is not 405, report POST is", async () => {
  const env = { DB: { prepare: () => { throw new Error("no db in test"); } } };
  const post = await worker.fetch(new Request(
    "https://x/api/service-claim/email-confirm?token=abc",
    { method: "POST", body: new URLSearchParams({}) }), env);
  assert.notEqual(post.status, 405);
  const report = await worker.fetch(new Request(
    "https://x/api/service-claim/report", { method: "POST" }), env);
  assert.equal(report.status, 405);
  assert.ok(Number(CACHE_VERSION) >= 27, CACHE_VERSION);
});

test("cycle24 taxonomy ES=EN parity and labels", () => {
  for (const [es, en] of [["diseño", "design"], ["base de datos", "database"],
      ["analítica", "analytics"], ["correo", "email"], ["seguridad", "security"],
      ["voz", "voice"], ["soporte", "support"], ["imágenes", "images"],
      ["música y audio", "Music & audio"]])
    assert.deepEqual(ids(es), ids(en), `${es} vs ${en}`);
  assert.equal(q("CI/CD").parsed.taxonomy, "ci");
  assert.ok(ids("CI/CD").includes("github-actions"));
});

test("cycle24 gratis = real 417, sort free sinks closed/finite, union too", () => {
  const real = full.filter(s => s.offer_type === "recurring_free" &&
    s.service_status === "open").length;
  assert.equal(q("gratis").list.length, real);
  assert.ok(q("gratis").list.every(s => s.offer_type === "recurring_free" &&
    s.service_status === "open"));
  const sorted = q("", { sort: "free" }).list;
  const firstFinite = sorted.findIndex(s => s.offer_type === "finite_free");
  const lastReal = sorted.map(s => s.offer_type).lastIndexOf("recurring_free");
  assert.ok(firstFinite > sorted.findIndex(s => s.offer_type === "recurring_free"));
  assert.ok(sorted.slice(0, real).every(s => s.offer_type === "recurring_free" &&
    s.service_status === "open"));
  const union = q("hosting o database", { sort: "free" }).list;
  assert.ok(!union.slice(0, 5).some(s =>
    ["closed", "winding_down"].includes(s.service_status)));
});

test("cycle24 relevance and prueba/creditos semantics, country contradiction", () => {
  assert.ok(ids("atención al cliente").slice(0, 5)
    .every(id => full.find(s => s.id === id).category === "ai-support"));
  assert.ok(!ids("resumir").slice(0, 5).some(id =>
    full.find(s => s.id === id).category === "ai-resume"));
  assert.ok(ids("ensayo").slice(0, 5).every(id =>
    ["ai-writing", "ai-education"].includes(full.find(s => s.id === id).category)));
  const voz = ids("clonar voz");
  assert.ok(!voz.slice(0, 5).includes("playht"));
  const fondo = ids("quitar fondo");
  assert.ok(fondo.indexOf("photoroom") < fondo.indexOf("erase-bg"));
  assert.ok(q("prueba").list.every(s => s.offer_type === "trial_credit"));
  assert.ok(q("créditos").list.every(s =>
    ["trial_credit", "one_time_package", "finite_free"].includes(s.offer_type)));
  assert.ok(q("prueba").list.length < q("créditos").list.length);
  const c = q("disponible en cuba y no disponible en cuba");
  assert.equal(c.contradiction, "country");
  assert.equal(c.list.length, 0);
  assert.equal(q("open source").parsed.openSource, true);
  assert.equal(q("sin registro").parsed.noSignup, true);
  assert.equal(q("free first").parsed.sortFreeFirst, true);
});

test("cycle24 API/MCP counts, limits, use_cases, scrub", () => {
  const st = datasetStats();
  assert.equal(st.with_real_free_tier, q("gratis").list.length);
  assert.ok(st.no_card_real_free <= st.no_card_required);
  assert.ok(categories().every(c => c.no_card_real_free <= c.no_card));
  const oa = openApi();
  const changes = oa.paths["/api/v1/changes"].get.parameters
    .find(p => p.name === "limit");
  assert.equal(changes.schema.maximum, 500);
  const mcp = handleMcp({ jsonrpc: "2.0", id: 1, method: "tools/call",
    params: { name: "listar_categorias", arguments: {} } });
  const body = JSON.parse(mcp.body.result.content[0].text);
  assert.ok(Array.isArray(body.use_cases) && body.use_cases.length > 0);
  assert.match(scrubChangeSummary("Update paid_from only"), /Record corrected/);
});

test("cycle24 sponsor guarantee founding-only, steps expose it", () => {
  assert.equal(CARD_STEPS.founding.click_guarantee, 50);
  assert.equal(CARD_STEPS.regular.click_guarantee, null);
  assert.equal(CARD_STEPS.category_sponsor.price_lock_months, null);
  assert.equal(sponsorGuarantee({ step: "regular", founding: 0,
    guarantee_target: 50 }, 0, Date.now()).status, "not_applicable");
  assert.equal(sponsorGuarantee({ step: "founding", founding: 1,
    guarantee_target: 50 }, 10, Date.now()).target, 50);
});

test("cycle24 badge finite/closed text, deno winding, cohere trial (cycle25)", async () => {
  const cohere = await badgeVerifyRecord("cohere");
  assert.match(cohere.record.badge_text, /none/);
  const deno = full.find(s => s.id === "deno-deploy");
  assert.equal(deno.service_status, "winding_down");
  assert.equal(full.find(s => s.id === "cohere").offer_type, "trial_credit");
});
