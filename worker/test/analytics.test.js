import { test } from "node:test";
import assert from "node:assert";
import { normalizePath, normalizeQuery, validateEvent, badgeSvg, serviceBadge } from "../src/lib.js";
import worker from "../src/index.js";

test("normalizePath bounds cardinality and strips query", () => {
  assert.equal(normalizePath("/Services/Google-Gemini-API/?utm=x#y"), "/services/google-gemini-api");
  assert.equal(normalizePath("/a/b/c/d/e"), "/a/b/c");
  assert.equal(normalizePath(""), "/");
  assert.equal(normalizePath("//evil.com/x"), "/evil.com/x");
  assert.ok(!normalizePath("/x<script>").includes("<"));
});

test("normalizeQuery lowercases, caps, rejects PII-ish", () => {
  assert.equal(normalizeQuery("  Free  LLM API! "), "free llm api");
  assert.equal(normalizeQuery("me@example.com"), null);
  assert.equal(normalizeQuery("call 123456789"), null);
  assert.equal(normalizeQuery("   "), null);
  assert.equal(normalizeQuery("x".repeat(100)).length, 60);
});

test("validateEvent", () => {
  assert.deepEqual(validateEvent({ type: "pageview", path: "/" }), { type: "pageview", key: "/" });
  assert.deepEqual(validateEvent({ type: "search_zero", query: "Foo Bar" }),
    { type: "search_zero", key: "foo bar" });
  assert.deepEqual(validateEvent({ type: "copy_address", path: "/?x=1" }),
    { type: "copy_address", key: "/" });
  assert.deepEqual(validateEvent({ type: "sponsor_click", path: "/sponsor/" }),
    { type: "sponsor_click", key: "/sponsor" });
  assert.ok(validateEvent({ type: "click" }).error);
  assert.ok(validateEvent({ type: "search" }).error);
  assert.ok(validateEvent(null).error);
});

test("badge svg escapes and colors", () => {
  assert.ok(badgeSvg("a<b", "x&y").includes("a&lt;b"));
  assert.equal(serviceBadge({ free: true, verified_at: "2026-12-17" }).status, 200);
  assert.ok(serviceBadge({ free: true, verified_at: "2026-12-17" }).svg.includes("verified 2026-12-17"));
  assert.ok(serviceBadge({ free: false }).svg.includes("#c0392b"));
  assert.equal(serviceBadge(undefined).status, 404);
});

// Minimal in-memory D1 fake covering the analytics SQL shapes.
function fakeDB() {
  const rows = new Map(); // day|type|key -> count
  const stmt = sql => ({
    bind(...args) { this.args = args; return this; },
    async run() {
      if (sql.includes("INSERT INTO analytics_counters")) {
        const [day, type, key] = this.args, k = `${day}|${type}|${key}`;
        rows.set(k, (rows.get(k) || 0) + 1);
      }
      return { meta: { changes: 1 } };
    },
    async all() {
      const parsed = [...rows].map(([k, c]) => {
        const [day, type, key] = k.split("|"); return { day, type, key, c };
      });
      const sumBy = (list, field) => {
        const m = new Map();
        for (const r of list) m.set(r[field], (m.get(r[field]) || 0) + r.c);
        return [...m].map(([v, c]) => ({ [field]: v, c }));
      };
      if (sql.includes("WHERE day=?")) return { results: sumBy(parsed.filter(r => r.day === this.args[0]), "type") };
      if (sql.includes("GROUP BY key")) return { results: sumBy(parsed.filter(r => r.type === this.args[0]), "key").sort((a, b) => b.c - a.c) };
      if (sql.includes("GROUP BY day")) return { results: sumBy(parsed.filter(r => r.type === "pageview"), "day") };
      if (sql.includes("GROUP BY type")) return { results: sumBy(parsed, "type") };
      return { results: [] };
    },
    async first() { return null; },
  });
  return { prepare: stmt, rows };
}

test("POST /api/event + GET /api/stats + badge route (fake D1)", async () => {
  const env = { DB: fakeDB() };
  const post = body => worker.fetch(new Request("https://w/api/event", {
    method: "POST", headers: { "Content-Type": "text/plain" }, body: JSON.stringify(body),
  }), env);
  assert.equal((await post({ type: "pageview", path: "/" })).status, 200);
  assert.equal((await post({ type: "pageview", path: "/" })).status, 200);
  assert.equal((await post({ type: "search_zero", query: "No Such Thing" })).status, 200);
  assert.equal((await post({ type: "support_click", path: "/" })).status, 200);
  assert.equal((await post({ type: "pledge_created", path: "/" })).status, 200);
  assert.equal((await post({ type: "nope" })).status, 400);

  const stats = await (await worker.fetch(new Request("https://w/api/stats"), env)).json();
  assert.equal(stats.totals.pageview, 2);
  assert.equal(stats.totals.search_zero, 1);
  assert.equal(stats.totals.support_click, 1);
  assert.equal(stats.totals.pledge_created, 1);
  assert.deepEqual(stats.top_zero_searches, [{ key: "no such thing", count: 1 }]);
  assert.equal(stats.daily_pageviews_30d.at(-1).pageviews, 2);

  const badge = await worker.fetch(new Request("https://w/badge/google-gemini-api.svg"), env);
  assert.equal(badge.status, 200);
  assert.match(badge.headers.get("Content-Type"), /image\/svg\+xml/);
  assert.ok((await badge.text()).includes("verified"));
  assert.equal((await worker.fetch(new Request("https://w/badge/no-such-id.svg"), env)).status, 404);
});
