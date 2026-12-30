import { test, beforeEach } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { handleNewsletter, validateSubscribe, isoWeek, previousIsoWeek,
  weeklyChanges, queueWeeklyIssue } from "../src/newsletter.js";
import { handleClaim, validateClaimStart, acceptableDomains,
  domainMatchesService, registrableDomain, completeness, completenessBadge,
  claimState, checkDnsTxt, checkBadgeEmbed } from "../src/claim.js";
import { SERVICES } from "../src/dataset.js";

const CLERK = SERVICES.find(s => s.id === "clerk"); // clerk.com, category auth
const SENTRY = SERVICES.find(s => s.id === "sentry"); // sentry.io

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
const nl = (path, body, opts = {}) => handleNewsletter(new Request(
  "https://w.example" + path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body) }), env, opts);
const cl = (path, body, opts = {}, headers = {}) => handleClaim(new Request(
  "https://w.example" + path, body === undefined
    ? { headers } : { method: "POST",
        headers: { "Content-Type": "application/json", ...headers },
        body: JSON.stringify(body) }), env, opts);
const adminGet = (handler, path) => handler(new Request("https://w.example" + path,
  { headers: { "X-Admin-Secret": "test-secret" } }), env, {});

// ---------- Newsletter ----------
test("validateSubscribe: consent, weekly-only, categories, honeypot", () => {
  assert.ok(validateSubscribe({ email: "a@b.co" }).error); // no consent
  assert.ok(validateSubscribe({ email: "a@b.co", consent: true, frequency: "daily" }).error);
  assert.ok(validateSubscribe({ email: "a@b.co", consent: true, categories: ["nope"] }).error);
  assert.ok(validateSubscribe({ email: "a@b.co", consent: true, website: "x" }).error);
  assert.ok(validateSubscribe({ email: "bad", consent: true }).error);
  const v = validateSubscribe({ email: "A@B.co", consent: true, categories: ["auth", "auth"] });
  assert.equal(v.email, "a@b.co");
  assert.deepEqual(v.categories, ["auth"]);
});

test("isoWeek/previousIsoWeek and weeklyChanges filter flagged + categories", () => {
  const wed = Date.parse("2026-12-30T12:00:00Z"); // Wednesday
  const w = isoWeek(wed);
  assert.equal(new Date(w.start).toISOString().slice(0, 10), "2026-12-28"); // Monday
  assert.equal(previousIsoWeek(wed).key, "2026-W52");
  const prev = previousIsoWeek(wed);
  const changes = [
    { service_id: "clerk", service: "Clerk", date: "2026-12-22", summary: "x", source_url: "https://clerk.com/pricing" },
    { service_id: "clerk", service: "Clerk", date: "2026-12-23", summary: "flag", type: "flagged", source_url: "https://clerk.com/pricing" },
    { service_id: "sentry", service: "Sentry", date: "2026-12-24", summary: "y", source_url: "https://sentry.io/pricing/" },
    { service_id: "clerk", service: "Clerk", date: "2026-12-29", summary: "this week", source_url: "https://clerk.com/pricing" },
  ];
  assert.equal(weeklyChanges(changes, prev).length, 2); // flagged + current week out
  assert.equal(weeklyChanges(changes, prev, ["auth"]).length, 1);
  assert.equal(weeklyChanges(changes, prev, ["monitoring"]).length, 1);
});

test("newsletter: double opt-in, resend throttle, issue once, unsubscribe deletes", async () => {
  const t0 = Date.parse("2026-12-20T10:00:00Z"); // Sunday, before W52 ends
  let r = await nl("/api/newsletter/subscribe", { email: "a@b.co", consent: true }, { now: t0 });
  assert.equal((await r.json()).status, "pending_confirmation");
  // Immediate re-subscribe must not queue a second confirmation (mail-bomb).
  r = await nl("/api/newsletter/subscribe", { email: "a@b.co", consent: true }, { now: t0 + 60e3 });
  assert.equal((await r.json()).throttled, true);
  assert.equal(env.DB.sqlite.prepare(
    "SELECT COUNT(*) c FROM newsletter_outbox WHERE kind='confirm'").get().c, 1);
  // Outbox is admin-only; token comes from it like the Himalaya dispatch.
  r = await nl("/api/newsletter/outbox");
  assert.equal(r.status, 401);
  const out = (await (await adminGet(handleNewsletter, "/api/newsletter/outbox")).json()).outbox;
  const token = new URL(out[0].confirm_url).searchParams.get("token");
  // No issue before confirmation, even with changes that week.
  const changes = [{ service_id: "clerk", service: "Clerk", date: "2026-12-22",
    summary: "Free MAU up", source_url: "https://clerk.com/pricing" }];
  const monday = Date.parse("2026-12-28T09:00:00Z");
  let q = await queueWeeklyIssue(env, { now: monday, changes });
  assert.equal(q.queued, 0);
  r = await handleNewsletter(new Request("https://w.example/api/newsletter/confirm",
    { method: "POST", body: new URLSearchParams({ token }) }), env, { now: t0 + 3600e3 });
  assert.match(await r.text(), /Subscribed/);
  // Already-active subscribe sends nothing new.
  r = await nl("/api/newsletter/subscribe", { email: "a@b.co", consent: true }, { now: t0 + 7200e3 });
  assert.equal((await r.json()).already, true);
  q = await queueWeeklyIssue(env, { now: monday, changes });
  assert.equal(q.queued, 1);
  assert.equal(q.issue_key, "2026-W52");
  q = await queueWeeklyIssue(env, { now: monday + 3600e3, changes });
  assert.equal(q.queued, 0); // dedupe: at most one issue per week
  const issues = env.DB.sqlite.prepare(
    "SELECT payload FROM newsletter_outbox WHERE kind='issue'").all();
  assert.equal(issues.length, 1);
  const payload = JSON.parse(issues[0].payload);
  assert.match(payload.body, /Free MAU up/);
  assert.match(payload.body, /Unsubscribe \(immediate/);
  assert.equal(payload.list_unsubscribe_post, true);
  // One-click POST via the signed issue link deletes everything.
  const unsub = new URL(payload.unsubscribe_url);
  r = await handleNewsletter(new Request("https://w.example" + unsub.pathname + unsub.search,
    { method: "POST" }), env, {});
  assert.equal((await r.json()).unsubscribed, true);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM newsletter_subscribers").get().c, 0);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM newsletter_outbox").get().c, 0);
});

test("newsletter: zero verified changes = zero email; stale pending pruned", async () => {
  const t0 = Date.parse("2026-12-20T10:00:00Z");
  await nl("/api/newsletter/subscribe", { email: "a@b.co", consent: true }, { now: t0 });
  const out = (await (await adminGet(handleNewsletter, "/api/newsletter/outbox")).json()).outbox;
  const token = new URL(out[0].confirm_url).searchParams.get("token");
  await handleNewsletter(new Request("https://w.example/api/newsletter/confirm",
    { method: "POST", body: new URLSearchParams({ token }) }), env, { now: t0 });
  await nl("/api/newsletter/subscribe", { email: "ghost@b.co", consent: true }, { now: t0 });
  const later = t0 + 40 * 86400e3;
  const q = await queueWeeklyIssue(env, { now: later, changes: [] });
  assert.equal(q.queued, 0);
  assert.match(q.skipped, /no verified changes/);
  // Unconfirmed ghost pruned after 30 days; confirmed subscriber kept.
  const emails = env.DB.sqlite.prepare("SELECT email FROM newsletter_subscribers").all();
  assert.deepEqual(emails.map(e => e.email), ["a@b.co"]);
});

// ---------- Claim: pure rules ----------
test("domains: only the service's own domain can claim", () => {
  assert.equal(registrableDomain("docs.clerk.com"), "clerk.com");
  assert.equal(registrableDomain("www.example.co.uk"), "example.co.uk");
  assert.deepEqual(acceptableDomains(CLERK), ["clerk.com"]);
  assert.equal(domainMatchesService("clerk.com", CLERK), true);
  assert.equal(domainMatchesService("docs.clerk.com", CLERK), false); // arbitrary subdomain != ownership
  assert.equal(domainMatchesService("clerk.com.evil.example", CLERK), false);
  assert.equal(domainMatchesService("evilclerk.com", CLERK), false);
  assert.equal(domainMatchesService("gmail.com", CLERK), false);
});

test("validateClaimStart: free-only, consent, method domain rules", () => {
  const base = { service_id: "clerk", method: "dns_txt", consent: true, contact_email: "a@b.co" };
  assert.equal(validateClaimStart(base).ok, true);
  assert.match(validateClaimStart({ ...base, boost: true }).error, /buys no ranking/);
  assert.match(validateClaimStart({ ...base, amount: 29 }).error, /buys no ranking/);
  assert.ok(validateClaimStart({ ...base, consent: false }).error);
  assert.ok(validateClaimStart({ ...base, domain: "evil.example" }).error);
  assert.ok(validateClaimStart({ service_id: "clerk", method: "email_domain",
    consent: true, contact_email: "me@gmail.com" }).error); // not service domain
  assert.equal(validateClaimStart({ service_id: "clerk", method: "email_domain",
    consent: true, contact_email: "team@clerk.com" }).domain, "clerk.com");
  assert.ok(validateClaimStart({ service_id: "clerk", method: "badge_embed",
    consent: true, contact_email: "a@b.co", page_url: "https://evil.example/" }).error);
  assert.ok(validateClaimStart({ service_id: "nope", method: "dns_txt",
    consent: true, contact_email: "a@b.co" }).error);
});

test("completeness + badge: owner-claimed only after verification, never 'verified'", () => {
  const now = Date.parse("2026-12-29T00:00:00Z");
  const c = completeness(CLERK, now);
  assert.ok(c.percent >= 80 && c.percent <= 100);
  const unclaimed = completenessBadge(CLERK, null, now);
  assert.match(unclaimed.svg, /unclaimed/);
  assert.doesNotMatch(unclaimed.svg, /owner-claimed/);
  const pending = { status: "pending", created_at: now };
  assert.match(completenessBadge(CLERK, pending, now).svg, /unclaimed/);
  const verified = { status: "verified", verified_at: now, reconfirmed_at: now };
  const badge = completenessBadge(CLERK, verified, now);
  assert.match(badge.svg, /owner-claimed/);
  assert.doesNotMatch(badge.svg, /verified/);
  // Past 90d + 30d grace: stale, no longer owner-claimed.
  const staleAt = now + 121 * 86400e3;
  assert.equal(claimState(verified, staleAt), "stale");
  assert.match(completenessBadge(CLERK, verified, staleAt).svg, /claim stale/);
  assert.equal(claimState(verified, now + 100 * 86400e3), "reconfirm_due");
});

test("checkDnsTxt / checkBadgeEmbed fail closed", async () => {
  const token = "a".repeat(64);
  const dnsOk = async url => ({ ok: true, json: async () => ({
    Status: 0, Answer: url.includes("_freequota-claim")
      ? [{ type: 16, name: "_freequota-claim.clerk.com",
           data: `"freequota-claim=${token}"` }] : [] }) });
  assert.equal((await checkDnsTxt("clerk.com", token, dnsOk)).ok, true);
  const dnsMiss = async () => ({ ok: true, json: async () => ({ Answer: [] }) });
  assert.equal((await checkDnsTxt("clerk.com", token, dnsMiss)).ok, false);
  const dnsDown = async () => { throw new Error("down"); };
  assert.equal((await checkDnsTxt("clerk.com", token, dnsDown)).ok, false);
  // Hardened: substring, apex-only and single-resolver sightings fail.
  const dnsSubstring = async () => ({ ok: true, json: async () => ({
    Status: 0, Answer: [{ type: 16, name: "_freequota-claim.clerk.com",
      data: `"x freequota-claim=${token} y"` }] }) });
  assert.equal((await checkDnsTxt("clerk.com", token, dnsSubstring)).ok, false);
  const dnsOneResolver = async url => ({ ok: true, json: async () => ({
    Status: 0, Answer: url.includes("cloudflare")
      ? [{ type: 16, name: "_freequota-claim.clerk.com",
           data: `"freequota-claim=${token}"` }] : [] }) });
  const one = await checkDnsTxt("clerk.com", token, dnsOneResolver);
  assert.equal(one.ok, false);
  assert.equal(one.resolvers_seen, 1);
  const dnsMultiString = async () => ({ ok: true, json: async () => ({
    Status: 0, Answer: [{ type: 16, name: "_freequota-claim.clerk.com.",
      data: `"freequota-claim=${token.slice(0, 32)}" "${token.slice(32)}"` }] }) });
  assert.equal((await checkDnsTxt("clerk.com", token, dnsMultiString)).ok, true);

  const pageOk = async () => ({ ok: true, url: "https://clerk.com/",
    text: async () => `<img src="https://w.example/api/service-claim/badge/clerk.svg?claim=${token}">` });
  assert.equal((await checkBadgeEmbed("https://clerk.com/", "clerk", token, CLERK, pageOk)).ok, true);
  const redirected = async () => ({ ok: true, url: "https://evil.example/",
    text: async () => "freequota-claim=" + token });
  assert.equal((await checkBadgeEmbed("https://clerk.com/", "clerk", token, CLERK, redirected)).ok, false);
  const empty = async () => ({ ok: true, url: "https://clerk.com/", text: async () => "hi" });
  assert.equal((await checkBadgeEmbed("https://clerk.com/", "clerk", token, CLERK, empty)).ok, false);
});

// ---------- Claim: full flows ----------
test("claim dns_txt: verify gates owner-claimed, report + suggest + reconfirm", async () => {
  const now = Date.parse("2026-12-29T10:00:00Z");
  let r = await cl("/api/service-claim/start",
    { service_id: "clerk", method: "dns_txt", consent: true, contact_email: "team@clerk.com" },
    { now });
  const start = await r.json();
  assert.equal(start.free, true);
  assert.match(start.next, /_freequota-claim\.clerk\.com/);
  // Badge still unclaimed before verification passes.
  r = await cl("/api/service-claim/badge/clerk.svg", undefined, { now });
  assert.match(await r.text(), /unclaimed/);
  // Wrong token and missing TXT both fail; nothing activates.
  r = await cl("/api/service-claim/verify",
    { claim_id: start.claim_id, token: "b".repeat(64) }, { now });
  assert.equal(r.status, 401);
  const dnsMiss = async () => ({ ok: true, json: async () => ({ Answer: [] }) });
  r = await cl("/api/service-claim/verify",
    { claim_id: start.claim_id, token: start.token }, { now, fetchImpl: dnsMiss });
  assert.equal(r.status, 422);
  const dnsOk = async () => ({ ok: true, json: async () => ({
    Status: 0, Answer: [{ type: 16, name: "_freequota-claim.clerk.com",
      data: `"freequota-claim=${start.token}"` }] }) });
  r = await cl("/api/service-claim/verify",
    { claim_id: start.claim_id, token: start.token }, { now, fetchImpl: dnsOk });
  const done = await r.json();
  assert.equal(done.status, "verified");
  assert.ok(done.owner_token);
  r = await cl("/api/service-claim/badge/clerk.svg", undefined, { now });
  assert.match(await r.text(), /owner-claimed/);
  // Second claim for the same listing is refused while verified.
  r = await cl("/api/service-claim/start",
    { service_id: "clerk", method: "dns_txt", consent: true, contact_email: "x@clerk.com" },
    { now });
  assert.equal(r.status, 409);
  // Report needs the owner token; contains completeness + ranking note.
  r = await cl("/api/service-claim/report?service_id=clerk", undefined, { now });
  assert.equal(r.status, 401);
  r = await cl("/api/service-claim/report?service_id=clerk", undefined, { now },
    { "X-Owner-Token": done.owner_token });
  const report = await r.json();
  assert.equal(report.claim.state, "verified");
  assert.match(report.ranking_note, /does not change ranking/);
  assert.equal(report.aggregates.pageviews_30d, null); // no analytics table here
  // Suggestion is stored for review, never auto-applied.
  r = await cl("/api/service-claim/suggest",
    { service_id: "clerk", field: "free_tier", value: "10k MAU free",
      source_url: "https://clerk.com/pricing" }, { now },
    { "X-Owner-Token": done.owner_token });
  assert.equal((await r.json()).status, "pending_review");
  // 1-click reconfirm link rotates and extends.
  const rec = new URL(done.reconfirm_url);
  r = await cl(rec.pathname + rec.search, undefined, { now: now + 80 * 86400e3 });
  assert.match(await r.text(), /Reconfirm/); // GET prefetch-safe
  r = await handleClaim(new Request("https://w.example" + rec.pathname,
    { method: "POST", body: new URLSearchParams({ token: rec.searchParams.get("token") }) }),
    env, { now: now + 80 * 86400e3 });
  assert.match(await r.text(), /Reconfirmed/);
  r = await cl(rec.pathname + rec.search, undefined, { now: now + 81 * 86400e3 });
  assert.match(await r.text(), /not valid/); // old link cannot be reused
});

test("claim email_domain: inbox link activates; public status hides email", async () => {
  const now = Date.parse("2026-12-29T10:00:00Z");
  let r = await cl("/api/service-claim/start",
    { service_id: "sentry", method: "email_domain", consent: true, contact_email: "team@sentry.io" },
    { now });
  assert.equal((await r.json()).status, "pending");
  r = await cl("/api/service-claim/status?service_id=sentry", undefined, { now });
  let status = await r.json();
  assert.equal(status.claimed, false);
  assert.equal(status.domain, null);
  const out = (await (await adminGet(handleClaim, "/api/service-claim/outbox")).json()).outbox;
  assert.equal(out[0].kind, "confirm");
  const confirm = new URL(out[0].confirm_url);
  r = await cl(confirm.pathname + confirm.search, undefined, { now: now + 60e3 });
  assert.match(await r.text(), /Confirm claim/); // GET is prefetch-safe
  r = await handleClaim(new Request("https://w.example" + confirm.pathname,
    { method: "POST", body: new URLSearchParams({ token: confirm.searchParams.get("token") }) }),
    env, { now: now + 60e3 });
  const html = await r.text();
  assert.match(html, /Listing claimed/);
  assert.match(html, /owner token/i);
  r = await cl("/api/service-claim/status?service_id=sentry", undefined, { now });
  status = await r.json();
  assert.equal(status.claimed, true);
  assert.equal(status.domain, "sentry.io");
  assert.doesNotMatch(JSON.stringify(status), /team@sentry\.io/);
  assert.ok(SENTRY);
});
