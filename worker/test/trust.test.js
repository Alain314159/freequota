import { test, beforeEach } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { handleTrust, providerSeal, canonicalJson, badgeVerifyRecord,
  validateReport, REPORT_OPTIONS } from "../src/trust.js";
import { acceptableDomains, checkBadgeEmbed, completenessBadge,
  domainMatchesService, registrableDomain, validateClaimStart,
  ensureClaims } from "../src/claim.js";
import { SERVICES } from "../src/dataset.js";
import worker from "../src/index.js";

const CLERK = SERVICES.find(s => s.id === "clerk"); // clerk.com
const NOW = Date.parse("2026-12-29T10:00:00Z");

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
const call = (path, body, headers = {}) => handleTrust(new Request(
  "https://w.example" + path, body === undefined
    ? { headers } : { method: "POST",
        headers: { "Content-Type": "application/json", ...headers },
        body: JSON.stringify(body) }), env, { now: NOW });
async function seedClaim(row) {
  await ensureClaims(env);
  env.DB.sqlite.prepare(`INSERT INTO service_claims
    (service_id,method,domain,contact_email,status,token_hash,created_at,verified_at,reconfirmed_at)
    VALUES(?,?,?,?,?,'x',?,?,?)`).run(row.service_id || "clerk",
    row.method || "dns_txt", row.domain || "clerk.com", "team@clerk.com",
    row.status || "verified", NOW - 86400e3,
    row.verified_at ?? NOW - 86400e3, row.reconfirmed_at ?? NOW);
}
async function shaHex(s) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
}

// ---------- Provider seal ----------
test("seal: provider-confirmed date only for a reconfirmed claim, never the reserved word", async () => {
  // Unclaimed: honest grey badge, no date.
  let r = await call("/api/provider-seal/clerk.svg");
  assert.equal(r.status, 200);
  let svg = await r.text();
  assert.match(svg, /not provider-confirmed/);
  assert.doesNotMatch(svg, /verified/i);
  // Pending claim: still not provider-confirmed.
  await seedClaim({ status: "pending", verified_at: null, reconfirmed_at: null });
  svg = await (await call("/api/provider-seal/clerk.svg")).text();
  assert.match(svg, /not provider-confirmed/);
  // Domain proof passed + reconfirmed: seal carries the reconfirm date.
  env.DB.sqlite.exec("DELETE FROM service_claims");
  await seedClaim({});
  svg = await (await call("/api/provider-seal/clerk.svg")).text();
  assert.match(svg, /provider-confirmed 2026-12-29/);
  assert.doesNotMatch(svg, /verified/i);
  const data = await (await call("/api/provider-seal/clerk/verify.json")).json();
  assert.equal(data.provider_confirmed, true);
  assert.equal(data.provider_confirmed_date, "2026-12-29");
  assert.equal(data.domain, "clerk.com");
  assert.equal(data.state, "provider_confirmed");
  assert.doesNotMatch(JSON.stringify(data), /verified/i);
  assert.equal(await shaHex(data.hash_record.canonical), data.hash_record.hash);
  assert.equal(data.hash_record.canonical, canonicalJson(data.record));
  assert.match(data.embed.html, /provider-seal\/clerk\.svg/);
  // .json alias serves the same record.
  const alias = await (await call("/api/provider-seal/clerk.json")).json();
  assert.equal(alias.hash_record.hash, data.hash_record.hash);
});

test("seal: stale, revoked, unreconfirmed and domain-moved claims get no seal", async () => {
  const base = { status: "verified", domain: "clerk.com", method: "dns_txt",
    verified_at: NOW - 86400e3, reconfirmed_at: NOW };
  assert.equal(providerSeal(CLERK, base, NOW).eligible, true);
  // Past 90d + 30d grace: stale wording, not provider-confirmed.
  const stale = providerSeal(CLERK, base, NOW + 121 * 86400e3);
  assert.equal(stale.eligible, false);
  assert.match(stale.svg, /provider confirmation stale/);
  assert.doesNotMatch(stale.svg, /verified/i);
  // Inside grace: still sealed (reconfirm due, not yet stale).
  assert.equal(providerSeal(CLERK, base, NOW + 100 * 86400e3).eligible, true);
  assert.equal(providerSeal(CLERK, { ...base, status: "revoked" }, NOW).eligible, false);
  assert.equal(providerSeal(CLERK, { ...base, reconfirmed_at: null }, NOW).eligible, false);
  assert.equal(providerSeal(CLERK, { ...base, verified_at: null }, NOW).eligible, false);
  assert.equal(providerSeal(CLERK,
    { ...base, reconfirmed_at: NOW - 2 * 86400e3 }, NOW).eligible, false); // before proof
  // Listing moved to another domain: old claim proves nothing here.
  assert.equal(providerSeal(CLERK, { ...base, domain: "evil.example" }, NOW).eligible, false);
  assert.equal(providerSeal(null, base, NOW).status, 404);
  const r = await call("/api/provider-seal/nope.svg");
  assert.equal(r.status, 404);
  assert.equal((await call("/api/provider-seal/nope/verify.json")).status, 404);
});

// ---------- Badge verify.json ----------
test("badge verify.json: canonical hash record recomputes, stable, 404 unknown", async () => {
  const r = await call("/badge/clerk/verify.json");
  assert.equal(r.status, 200);
  const data = await r.json();
  assert.equal(data.schema, "freequota.badge-verify/v1");
  assert.equal(data.service_id, "clerk");
  assert.equal(typeof data.has_free_tier, "boolean");
  assert.match(data.badge_text, /^free tier:/);
  assert.match(data.checked_at, /^\d{4}-\d{2}-\d{2}$/);
  assert.equal(data.hash_record.algorithm, "sha-256");
  assert.equal(await shaHex(data.hash_record.canonical), data.hash_record.hash);
  assert.equal(data.hash_record.canonical, canonicalJson(data.record));
  // Deterministic: same record, same hash, every call (no timestamps).
  const again = await badgeVerifyRecord("clerk");
  assert.equal(again.hash_record.hash, data.hash_record.hash);
  // Tampering with any field breaks the hash.
  const tampered = { ...data.record, has_free_tier: !data.record.has_free_tier };
  assert.notEqual(await shaHex(canonicalJson(tampered)), data.hash_record.hash);
  assert.equal((await call("/badge/nope/verify.json")).status, 404);
  assert.equal(await badgeVerifyRecord("nope"), null);
  // Canonical form is key-order independent.
  assert.equal(canonicalJson({ b: 1, a: { d: 2, c: 3 } }),
    canonicalJson({ a: { c: 3, d: 2 }, b: 1 }));
});

// ---------- Waze-style quick reports ----------
test("report: options, stored pending_review, dedupe, honeypot, validation", async () => {
  const opts = await (await call("/api/report/options")).json();
  assert.deepEqual(opts.options.map(o => o.id), REPORT_OPTIONS.map(o => o.id));
  assert.ok(opts.options.some(o => o.id === "free_tier_gone"));

  let r = await call("/api/report",
    { service_id: "clerk", option: "card_now_required", note: "  card asked at signup  " },
    { "CF-Connecting-IP": "203.0.113.7" });
  assert.equal(r.status, 201);
  const created = await r.json();
  assert.equal(created.status, "pending_review");
  const row = env.DB.sqlite.prepare("SELECT * FROM service_reports").get();
  assert.equal(row.option, "card_now_required");
  assert.equal(row.note, "card asked at signup");
  assert.equal(row.status, "pending_review");
  assert.doesNotMatch(JSON.stringify(row), /203\.0\.113\.7/); // raw IP never stored
  // Same reporter + service + option inside 24h: duplicate, no new row.
  r = await call("/api/report", { service_id: "clerk", option: "card_now_required" },
    { "CF-Connecting-IP": "203.0.113.7" });
  assert.equal((await r.json()).duplicate, true);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM service_reports").get().c, 1);
  // Honeypot: ok on the surface, nothing stored.
  r = await call("/api/report",
    { service_id: "clerk", option: "other", website: "http://spam.example" });
  assert.equal((await r.json()).ok, true);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM service_reports").get().c, 1);
  // Validation fails closed.
  assert.equal((await call("/api/report", { service_id: "nope", option: "other" })).status, 400);
  assert.equal((await call("/api/report", { service_id: "clerk", option: "rank_boost" })).status, 400);
  assert.equal((await call("/api/report",
    { service_id: "clerk", option: "other", note: "x".repeat(281) })).status, 400);
  assert.equal((await call("/api/report",
    { service_id: "clerk", option: "other", source_url: "http://clerk.com/pricing" })).status, 400);
  assert.ok(validateReport({ service_id: "clerk", option: "still_correct",
    source_url: "https://clerk.com/pricing" }).ok);
});

test("report: rate limit per reporter, admin queue + human review decision", async () => {
  const ip = { "CF-Connecting-IP": "198.51.100.9" };
  const services = SERVICES.slice(0, 6).map(s => s.id);
  let last;
  for (const id of services)
    last = await call("/api/report", { service_id: id, option: "limits_changed" }, ip);
  assert.equal(last.status, 429); // 5/hour stored, 6th refused
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM service_reports").get().c, 5);
  // A different reporter is unaffected.
  const other = await call("/api/report",
    { service_id: services[0], option: "price_changed" },
    { "CF-Connecting-IP": "198.51.100.10" });
  assert.equal(other.status, 201);
  // Queue is admin-only and never exposes reporter hashes.
  assert.equal((await call("/api/report/queue")).status, 401);
  const queue = await (await call("/api/report/queue", undefined,
    { "X-Admin-Secret": "test-secret" })).json();
  assert.equal(queue.reports.length, 6);
  assert.doesNotMatch(JSON.stringify(queue), /reporter_hash/);
  // Human decision: accepted is recorded, dataset untouched, no re-review.
  const id = queue.reports[0].id;
  let r = await call("/api/report/review", { report_id: id, decision: "accepted" },
    { "X-Admin-Secret": "test-secret" });
  assert.equal((await r.json()).status, "accepted");
  r = await call("/api/report/review", { report_id: id, decision: "dismissed" },
    { "X-Admin-Secret": "test-secret" });
  assert.equal(r.status, 404); // already decided
  r = await call("/api/report/review", { report_id: id, decision: "publish" },
    { "X-Admin-Secret": "test-secret" });
  assert.equal(r.status, 400);
  assert.equal((await call("/api/report/review",
    { report_id: id, decision: "dismissed" })).status, 401);
});

// ---------- Claim domain strengthening ----------
test("domains: shared-platform tenants cannot claim each other's listings", () => {
  for (const host of ["foo.github.io", "foo.pages.dev", "foo.workers.dev",
      "foo.vercel.app", "foo.netlify.app", "foo.herokuapp.com",
      "foo.firebaseapp.com", "foo.web.app", "foo.blogspot.com"]) {
    const svc = { url: `https://${host}/`, source_url: `https://${host}/pricing` };
    assert.deepEqual(acceptableDomains(svc), [host], host);
    assert.equal(domainMatchesService(host, svc), true, host);
    assert.equal(domainMatchesService("docs." + host, svc), false, host); // arbitrary subdomain != ownership
    const platform = host.split(".").slice(1).join(".");
    assert.equal(domainMatchesService("evil." + platform, svc), false, host);
    assert.equal(domainMatchesService(platform, svc), false, host);
  }
  // Multi-label country suffixes: neighbour under the same suffix is out.
  const uk = { url: "https://www.example.co.uk/pricing",
    source_url: "https://example.co.uk/pricing" };
  assert.equal(domainMatchesService("example.co.uk", uk), true);
  assert.equal(domainMatchesService("other.co.uk", uk), false);
  assert.equal(domainMatchesService("co.uk", uk), false);
  assert.equal(registrableDomain("a.b.example.com.au"), "example.com.au");
});

test("domains: IPs, homoglyphs, schemes, ports, lengths fail closed", () => {
  assert.equal(registrableDomain("127.0.0.1"), null);
  assert.equal(registrableDomain("192.168.1.1"), null);
  assert.equal(domainMatchesService("127.0.0.1", CLERK), false);
  assert.equal(registrableDomain("cl\u0435rk.com"), null); // Cyrillic e
  assert.equal(domainMatchesService("xn--clrk-2ya.com", CLERK), false);
  for (const bad of ["https://clerk.com", "clerk.com:443", "clerk.com/path",
      "user@clerk.com", "clerk..com", "-clerk.com", "clerk-.com",
      "clerk.com-", "clerk_com", "localhost", "", "a".repeat(64) + ".com",
      ("a.".repeat(130)) + "com"])
    assert.equal(domainMatchesService(bad, CLERK), false, bad);
  // Trailing dot + case + www normalize to the real domain, stored clean.
  const v = validateClaimStart({ service_id: "clerk", method: "dns_txt",
    consent: true, contact_email: "a@b.co", domain: "WWW.Clerk.COM." });
  assert.equal(v.ok, true);
  assert.equal(v.domain, "clerk.com");
  const e = validateClaimStart({ service_id: "clerk", method: "email_domain",
    consent: true, contact_email: "Team@Clerk.com." });
  assert.equal(e.ok, true);
  assert.equal(e.domain, "clerk.com");
  // Email lookalikes stay out, subdomains of the real domain stay in.
  for (const bad of ["team@clerk.com.evil.example", "team@evilclerk.com",
      "team@clerk-com.example", "team@@clerk.com"])
    assert.ok(validateClaimStart({ service_id: "clerk", method: "email_domain",
      consent: true, contact_email: bad }).error, bad);
  assert.ok(validateClaimStart({ service_id: "clerk", method: "email_domain",
    consent: true, contact_email: "team@support.clerk.com" }).error); // subdomain inbox != ownership
  // Badge-embed page_url: credentials and lookalike hosts rejected.
  for (const bad of ["https://clerk.com@evil.example/", "https://evil.example/#@clerk.com",
      "http://clerk.com/", "https://clerk.com.evil.example/"])
    assert.ok(validateClaimStart({ service_id: "clerk", method: "badge_embed",
      consent: true, contact_email: "a@b.co", page_url: bad }).error, bad);
});

test("domains: badge embed https downgrade rejected; completeness rechecks domain", async () => {
  const token = "a".repeat(64);
  const downgrade = async () => ({ ok: true, url: "http://clerk.com/",
    text: async () => "freequota-claim=" + token });
  assert.equal((await checkBadgeEmbed("https://clerk.com/", "clerk", token, CLERK, downgrade)).ok,
    false);
  // A claim whose domain no longer matches the listing shows unclaimed.
  const moved = { status: "verified", domain: "evil.example",
    verified_at: NOW, reconfirmed_at: NOW };
  assert.match(completenessBadge(CLERK, moved, NOW).svg, /unclaimed/);
  const own = { ...moved, domain: "clerk.com" };
  assert.match(completenessBadge(CLERK, own, NOW).svg, /owner-claimed/);
});

// ---------- Wiring through index.js ----------
test("index wiring: seal, verify.json and report routes answer", async () => {
  const realNow = Date.now();
  await seedClaim({ verified_at: realNow - 86400e3, reconfirmed_at: realNow });
  let r = await worker.fetch(new Request("https://w/api/provider-seal/clerk.svg"), env);
  assert.equal(r.status, 200);
  assert.match(await r.text(),
    new RegExp("provider-confirmed " + new Date(realNow).toISOString().slice(0, 10)));
  r = await worker.fetch(new Request("https://w/badge/clerk/verify.json"), env);
  assert.equal(r.status, 200);
  assert.equal((await r.json()).service_id, "clerk");
  r = await worker.fetch(new Request("https://w/api/report", { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ service_id: "clerk", option: "still_correct" }) }), env);
  assert.equal(r.status, 201);
  r = await worker.fetch(new Request("https://w/"), env);
  const root = await r.json();
  for (const ep of ["/api/provider-seal/<service-id>.svg",
      "/badge/<service-id>/verify.json", "/api/report"])
    assert.ok(root.endpoints.includes(ep), ep);
});

test("reporter reputation tiers + badge under review threshold", async () => {
  const { reputationTier, BADGE_UNDER_REVIEW_MIN_REPORTERS } = await import("../src/trust.js");
  assert.equal(reputationTier(0, 0).tier, "new");
  assert.equal(reputationTier(9, 1).tier, "trusted");
  assert.equal(reputationTier(1, 9).tier, "low");
  assert.equal(BADGE_UNDER_REVIEW_MIN_REPORTERS, 3);
});
