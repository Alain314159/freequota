import { test } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { normalizePath, normalizeQuery, normalizeHost, pageType, validateEvent,
  badgeSvg, serviceBadge, sponsorGuarantee } from "../src/lib.js";
import worker from "../src/index.js";

test("normalizePath bounds cardinality and strips query", () => {
  assert.equal(normalizePath("/Services/Google-Gemini-API/?utm=x#y"), "/services/google-gemini-api");
  assert.equal(normalizePath("/a/b/c/d/e"), "/a/b/c");
  assert.equal(normalizePath(""), "/");
  assert.ok(!normalizePath("/x<script>").includes("<"));
});

test("normalizeQuery lowercases, caps, rejects PII-ish", () => {
  assert.equal(normalizeQuery("  Free  LLM API! "), "free llm api");
  assert.equal(normalizeQuery("me@example.com"), null);
  assert.equal(normalizeQuery("call 123456789"), null);
  assert.equal(normalizeQuery("x".repeat(100)).length, 60);
});

test("host/language/page-type dimensions are coarse", () => {
  assert.equal(normalizeHost("https://www.Google.com/search?q=secret"), "google.com");
  assert.equal(normalizeHost(""), "direct");
  assert.equal(normalizeHost("https://freequota.pages.dev/x"), "internal");
  assert.equal(normalizeHost("not a host!!"), "unknown");
  assert.equal(pageType("/"), "home");
  assert.equal(pageType("/services/foo/"), "service");
  assert.equal(pageType("/es/best/free-llm-apis/"), "es_best");
  assert.equal(pageType("/privacy/"), "privacy");
});

test("validateEvent fans pageview out and allowlists keys", () => {
  const pv = validateEvent({ type: "pageview", path: "/best/x/?q=1",
    referrer_host: "news.ycombinator.com", language: "es-ES", device: "mobile" });
  assert.equal(pv.key, "/best/x");
  assert.deepEqual(pv.events.map(e => e.type),
    ["pageview", "referrer", "language", "page_type", "device"]);
  assert.equal(pv.events[2].key, "es");
  assert.equal(validateEvent({ type: "filter_use", key: "free:yes" }).key, "free:yes");
  assert.ok(validateEvent({ type: "filter_use", key: "free:maybe" }).error);
  assert.ok(validateEvent({ type: "error", key: "stack trace here" }).error);
  assert.equal(validateEvent({ type: "outbound_click", host: "https://Example.com/a?b=c" }).key, "example.com");
  assert.equal(validateEvent({ type: "sponsor_card_click", sponsor_id: 7 }).key, "sponsor:7");
  assert.ok(validateEvent({ type: "click" }).error);
});

test("badge svg escapes and colors", () => {
  assert.ok(badgeSvg("a<b", "x&y").includes("a&lt;b"));
  assert.equal(serviceBadge({ free: true, verified_at: "2026-12-17" }).status, 200);
  assert.equal(serviceBadge(undefined).status, 404);
});

test("sponsor guarantee states", () => {
  const row = { founding: 1, step: "founding", starts_at: 0, ends_at: 30 * 86400e3, guarantee_target: 50 };
  assert.equal(sponsorGuarantee(row, 10, 1000).status, "in_progress");
  assert.equal(sponsorGuarantee(row, 50, 1000).status, "met");
  assert.equal(sponsorGuarantee(row, 49, 31 * 86400e3).status, "extension_due");
  assert.equal(sponsorGuarantee({ ...row, extension_granted_at: 1,
    extension_ends_at: 60 * 86400e3 }, 3, 40 * 86400e3).status, "extension_active");
});

function makeDb() {
  const sqlite = new DatabaseSync(":memory:");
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
const VID = "11111111-2222-4333-8444-555555555555";
const VID2 = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee";
const SID = "12345678-1234-4234-8234-123456789abc";

test("events: consent uniques/sessions, DNT/opt-out, stats breakdowns", async () => {
  const env = { DB: makeDb(), ANALYTICS_SALT: "test-salt" };
  const post = (body, headers = {}) => worker.fetch(new Request("https://w/api/event", {
    method: "POST", headers: { "Content-Type": "text/plain",
      "CF-IPCountry": "ES", "CF-Connecting-IP": "203.0.113.9", ...headers },
    body: JSON.stringify(body) }), env);
  const pv = { type: "pageview", path: "/", referrer_host: "google.com",
    language: "es", device: "mobile", consent: true, visitor_id: VID, session_id: SID };
  assert.equal((await post(pv)).status, 200);
  assert.equal((await post({ ...pv, path: "/best/free-llm-apis/" })).status, 200);
  assert.equal((await post({ ...pv, visitor_id: VID2 })).status, 200);
  // No consent: bare pageview counts pageview + daily IP-hash unique,
  // but no cookie unique/session rows and no dimensions.
  assert.equal((await post({ type: "pageview", path: "/" })).status, 200);
  assert.equal((await post({ type: "pageview", path: "/privacy/" },
    { "CF-Connecting-IP": "198.51.100.7" })).status, 200);
  // Non-pageview events without consent are ignored server-side.
  const nc = await (await post({ type: "search_zero", query: "no consent thing" })).json();
  assert.equal(nc.ignored, "no_consent");
  // DNT and opt-out: nothing recorded.
  assert.equal((await post(pv, { DNT: "1" })).status, 200);
  assert.equal((await post({ ...pv, opt_out: true })).status, 200);
  await post({ type: "search_zero", query: "No Such Thing", consent: true, visitor_id: VID });
  await post({ type: "filter_use", key: "nocard:on", consent: true, visitor_id: VID });
  await post({ type: "outbound_click", host: "example.com", consent: true, visitor_id: VID });
  assert.equal((await post({ type: "nope" })).status, 400);

  const stats = await (await worker.fetch(new Request("https://w/api/stats"), env)).json();
  assert.equal(stats.totals.pageview, 5); // DNT/opt-out excluded, no-consent bare pageviews included
  assert.equal(stats.visitors.today.uniques, 2);
  assert.equal(stats.visitors.today.new, 2);
  assert.equal(stats.visitors.today.returning, 0);
  assert.equal(stats.sessions.today.sessions, 1);
  assert.equal(stats.sessions.today.pages_per_session, 3);
  assert.deepEqual(stats.countries, [{ key: "ES", count: 3 }]); // consent only
  assert.deepEqual(stats.top_referrers, [{ key: "google.com", count: 3 }]);
  assert.equal(stats.ip_visitors.today.uniques, 2); // two IPs, consent or not
  assert.equal(stats.ip_visitors.today.pageviews, 5);
  assert.ok(stats.series_break.includes("2026-12-29"));
  assert.deepEqual(stats.top_zero_searches, [{ key: "no such thing", count: 1 }]);
  assert.equal(stats.weekly.last_7d.pageview, 5);
  // Raw IDs/IP never stored.
  const dump = JSON.stringify(env.DB.sqlite.prepare(
    "SELECT * FROM analytics_visitors").all()) + JSON.stringify(
    env.DB.sqlite.prepare("SELECT * FROM analytics_ip_days").all());
  assert.ok(!dump.includes(VID) && !dump.includes("203.0.113")
    && !dump.includes("198.51.100"));
  const badge = await worker.fetch(new Request("https://w/badge/google-gemini-api.svg"), env);
  assert.equal(badge.status, 200);
  const stats2 = await (await worker.fetch(new Request("https://w/api/stats"), env)).json();
  assert.equal(stats2.totals.badge_fetch, 1);
});
