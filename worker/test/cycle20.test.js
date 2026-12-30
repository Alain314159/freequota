import { test, beforeEach } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import worker from "../src/index.js";
import { handleNewsletter, queueWeeklyIssue } from "../src/newsletter.js";
import { MAGIC_TTL_MS, readmeSnippet } from "../src/account.js";
import { serviceBadge } from "../src/lib.js";
import { CACHE_VERSION } from "../src/cache-proxy.js";
import { recentChanges, CHANGE_TYPES, searchServices } from "../src/agent-api.js";
import { FQSearch } from "../src/search-core.js";
import { SERVICES } from "../src/dataset.js";
import { isSustainableFree, hasFreeApi, parseCeilings,
  mergeFavoritesReport } from "../../site/retention.js";

function makeDb() {
  const sqlite = new DatabaseSync(":memory:");
  sqlite.exec(readFileSync(new URL("../migrations/0001_init.sql", import.meta.url), "utf8"));
  const wrap = (sql, args = []) => ({
    bind: (...a) => wrap(sql, a),
    first: async () => sqlite.prepare(sql).get(...args) ?? null,
    all: async () => ({ results: sqlite.prepare(sql).all(...args) }),
    run: async () => {
      const r = sqlite.prepare(sql).run(...args);
      return { meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } };
    },
  });
  return { sqlite, prepare: sql => wrap(sql) };
}
let env;
beforeEach(() => {
  env = { DB: makeDb(), SPONSOR_ADMIN_SECRET: "test-secret", ANALYTICS_SALT: "salt" };
});

test("cycle20 router: newsletter confirm POST is not 405", async () => {
  const r = await worker.fetch(new Request(
    "https://w.example/api/newsletter/confirm",
    { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: "token=" + "a".repeat(64) }), env);
  assert.notEqual(r.status, 405);
  const g = await worker.fetch(new Request(
    "https://w.example/api/newsletter/confirm?token=" + "a".repeat(64)), env);
  assert.notEqual(g.status, 405);
});

test("cycle20 magic TTL outlives 30min dispatch; cache27; badge stale/removed", () => {
  assert.ok(MAGIC_TTL_MS >= 60 * 60e3);
  assert.ok(Number(CACHE_VERSION) >= 27, CACHE_VERSION);
  const stale = serviceBadge({ name: "X", free: true, verified_at: "2026-01-01" },
    Date.parse("2026-12-30T00:00:00Z"));
  assert.match(stale.svg, /stale/);
  assert.equal(serviceBadge(undefined).status, 404);
  assert.match(serviceBadge(undefined).svg, /unknown \/ removed/);
  assert.match(readmeSnippet({ title: "a](b) [x]", slug: "s" }, "https://w"),
    /a\\\]\\\(b\\\) \\\[x\\\]/);
});

test("cycle24 newsletter pending prefs NOT planted while throttled + prune by last confirm", async () => {
  const t0 = Date.parse("2026-12-20T10:00:00Z");
  const sub = (cats, now) => handleNewsletter(new Request(
    "https://w.example/api/newsletter/subscribe",
    { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "a@b.co", consent: true, categories: cats }) }),
    env, { now });
  await sub(["auth"], t0);
  const r = await sub(["database"], t0 + 60e3);
  assert.equal((await r.json()).throttled, true);
  const row = env.DB.sqlite.prepare(
    "SELECT categories,pending_categories FROM newsletter_subscribers WHERE email='a@b.co'").get();
  assert.notDeepEqual(JSON.parse(row.pending_categories || "[]"), ["database"]); // cycle27 anti-plant
  // Old created_at but recent last_confirm_sent_at survives pruning.
  env.DB.sqlite.prepare(`UPDATE newsletter_subscribers
    SET created_at=?, last_confirm_sent_at=?`).run(t0 - 40 * 86400e3, t0);
  await queueWeeklyIssue(env, { now: t0 + 86400e3, changes: [] });
  assert.equal(env.DB.sqlite.prepare(
    "SELECT COUNT(*) c FROM newsletter_subscribers").get().c, 1);
});

test("cycle20 weekly queue catches up missed weeks, deduped", async () => {
  const t0 = Date.parse("2026-12-01T10:00:00Z");
  await handleNewsletter(new Request("https://w.example/api/newsletter/subscribe",
    { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "a@b.co", consent: true }) }), env, { now: t0 });
  const out = env.DB.sqlite.prepare(
    "SELECT payload FROM newsletter_outbox WHERE kind='confirm'").get();
  const token = new URL(JSON.parse(out.payload).confirm_url).searchParams.get("token");
  await handleNewsletter(new Request(
    "https://w.example/api/newsletter/confirm",
    { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: "token=" + token }), env, { now: t0 + 60e3 });
  const changes = [
    { service_id: "clerk", service: "Clerk", date: "2026-12-08", summary: "x", source_url: "https://clerk.com/pricing" },
    { service_id: "clerk", service: "Clerk", date: "2026-12-22", summary: "y", source_url: "https://clerk.com/pricing" },
  ];
  const now = Date.parse("2026-12-30T12:00:00Z");
  const q1 = await queueWeeklyIssue(env, { now, changes });
  assert.equal(q1.queued, 1, JSON.stringify(q1)); // catch-up capped at one/week
  const q2 = await queueWeeklyIssue(env, { now, changes });
  assert.equal(q2.queued, 0);
});

test("cycle20 changes type correction vs provider; card=false contract", () => {
  assert.ok(CHANGE_TYPES.includes("correction"));
  assert.ok(CHANGE_TYPES.includes("provider_change"));
  const corr = recentChanges({ type: "correction", limit: 100 });
  assert.ok(corr.total > 0 && corr.results.every(c => c.type === "correction"));
  const r = searchServices({ q: "credit card", card: false });
  assert.equal(r.total, 0);
  assert.equal(r.contradiction, "card");
});

test("cycle20 sustainable/quiz/ceiling/merge report", () => {
  const by = id => SERVICES.find(s => s.id === id);
  for (const id of ["flo", "v0-by-vercel", "akkio", "pitch", "fly-io"])
    assert.equal(isSustainableFree(by(id)), true, id);
  for (const id of ["claap", "fellow", "cline", "daytona"])
    assert.equal(isSustainableFree(by(id)), false, id);
  assert.equal(hasFreeApi(by("soniox")), false);
  assert.equal(hasFreeApi(by("google-translate")), false);
  const ceil = parseCeilings("100 GB bandwidth/mo, 50,000 emails/mo, 10 GB upload storage, 100 MB per upload");
  assert.ok(ceil.some(c => c.unit === "bandwidth-gb-month" && c.amount === 100));
  assert.ok(ceil.some(c => c.unit === "emails-month" && c.amount === 50000));
  assert.ok(ceil.every(c => c.amount !== 0.1));
  assert.equal(mergeFavoritesReport(["a"], ["b", "c"], 2).truncated, 1);
  const slug = FQSearch.coreSearch(SERVICES, { q: "ai-video" });
  assert.ok(slug.list.every(s => s.category === "ai-video"));
  const cu = FQSearch.coreSearch(SERVICES, { q: "", country: "CU" });
  assert.ok(!cu.list.some(s => s.id === "chatgpt-app"));
});
