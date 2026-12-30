import { test } from "node:test";
import assert from "node:assert";
import { FQSearch } from "../src/search-core.js";
import { SERVICES } from "../src/dataset.js";
import { handleApi, handleMcp } from "../src/agent-api.js";
import { domainMatchesService, checkBadgeEmbed, badgeEmbedSnippet } from "../src/claim.js";
import { validateSubscribe, NEWSLETTER_CATEGORIES } from "../src/newsletter.js";
import { validateFastTrack, validateCoupon, relaunchEligible, CARD_STEPS, stepsPublic } from "../src/sponsor-steps.js";
import { parseCeilings, isSustainableFree } from "../../site/retention.js";

const clerk = SERVICES.find(s => s.id === "clerk");
const run = q => FQSearch.coreSearch(SERVICES, { q }).list;

test("cycle18 search: Spanish nouns/plurals and negations", () => {
  for (const q of ["investigación", "desarrollo", "voces", "ensayos"])
    assert.ok(run(q).length > 0, q);
  const noClosed = run("sin cerrado");
  assert.ok(noClosed.length > 0 && noClosed.every(s => s.status !== "closed"));
  const noTrial = run("sin prueba gratuita");
  assert.ok(noTrial.length > 0 && noTrial.every(s => !FQSearch.isTrialOffer(s)));
  const wm = run("con marca de agua");
  assert.ok(wm.length > 0 && wm.every(s => s.watermark_free === true));
  assert.equal(run("free trial").length, run("prueba gratuita").length);
  assert.ok(run("free trial").every(s => FQSearch.isTrialOffer(s)));
  assert.equal(FQSearch.isTrialOffer({ has_free_tier: false, free_tier: "No free trial; free tier 100/day" }), false);
  assert.equal(FQSearch.isTrialOffer({ has_free_tier: false, free_tier: "No free tier; 14-day free trial" }), true);
});

test("cycle18 ranking: category matches not buried", () => {
  assert.equal(run("legal")[0].category, "ai-legal");
  assert.equal(run("foto perfil")[0].id, "headshotpro");
  assert.notEqual(run("hosting")[0].id, "hostinger");
  assert.equal(run("Hostinger")[0].id, "hostinger-ai-builder");
});

test("cycle18 claim: subdomain and generic badge do not prove ownership", async () => {
  assert.equal(domainMatchesService("docs.clerk.com", clerk), false);
  assert.equal(domainMatchesService("clerk.com", clerk), true);
  const generic = async () => ({ ok: true, url: "https://clerk.com/",
    text: async () => `<img src="https://w.example/badge/clerk.svg">` });
  assert.equal((await checkBadgeEmbed("https://clerk.com/", "clerk", "tok123", clerk, generic)).ok, false);
  const bound = async () => ({ ok: true, url: "https://clerk.com/",
    text: async () => badgeEmbedSnippet("clerk", "tok123").html });
  assert.equal((await checkBadgeEmbed("https://clerk.com/", "clerk", "tok123", clerk, bound)).ok, true);
});

test("cycle18 newsletter categories: all selectable, all means all", () => {
  const v = validateSubscribe({ email: "a@b.co", consent: true,
    categories: [...NEWSLETTER_CATEGORIES] });
  assert.equal(v.ok, true); assert.deepEqual(v.categories, []);
  assert.ok(NEWSLETTER_CATEGORIES.length > 20);
});

test("cycle18 sponsor steps validators reject garbage; card steps published", () => {
  assert.equal(CARD_STEPS.founding.price_usdt, 29);
  assert.equal(CARD_STEPS.regular.price_usdt, 49);
  assert.equal(CARD_STEPS.category_sponsor.price_usdt, 19);
  assert.ok(stepsPublic().card_steps.regular);
  assert.ok(validateFastTrack({ name: "", url: "http://x" }).error);
  assert.ok(validateCoupon({ code: "a b", url: "https://x.dev", expires_at: "2999-01-01" }).error);
  assert.equal(relaunchEligible({ type: "limit_changed", verified_at: "2026-12-20" },
    Date.parse("2026-12-30T00:00:00Z")).ok, false); // no source_url
});

test("cycle18 API/MCP parity: changes validation, null fields, offset/null args", () => {
  const p = s => new URLSearchParams(s);
  assert.equal(handleApi("/api/v1/changes", p("service=nope")).status, 400);
  assert.equal(handleApi("/api/v1/changes", p("type=nope")).status, 400);
  assert.equal(handleApi("/api/v1/changes", p("since=2026-13-01")).status, 400);
  const ok = handleApi("/api/v1/changes", p("limit=1"));
  assert.equal(ok.status, 200);
  for (const k of ["date", "service", "service_id", "summary", "source_url", "type"])
    assert.ok(k in ok.body.results[0], k);
  const mcp = args => handleMcp({ jsonrpc: "2.0", id: 1, method: "tools/call",
    params: { name: "buscar_servicios", arguments: args } });
  assert.equal(mcp({ country: "ZZ" }).body.error.code, -32602);
  assert.equal(mcp({ offset: 100001 }).body.error.code, -32602);
  assert.equal(mcp({ q: null }).body.error.code, -32602);
});

test("cycle18 ceiling qualifiers and finite stack0", () => {
  const units = t => parseCeilings(t).map(c => c.unit);
  assert.ok(!units("10 GB per file upload").includes("storage-gb"));
  assert.ok(!units("1000 requests/day per user").includes("requests-day"));
  assert.ok(units("1000 req/day").includes("requests-day"));
  assert.ok(units("requests: 1000/day").includes("requests-day"));
  assert.ok(units("unlimited file storage").includes("storage-gb"));
  assert.equal(isSustainableFree({ has_free_tier: true,
    free_tier: "300 AI credits total, do not renew", expires: "never" }), false);
  assert.equal(isSustainableFree({ has_free_tier: true,
    free_tier: "100 req/day plus 300 signup credits", expires: "daily reset" }), true);
});
