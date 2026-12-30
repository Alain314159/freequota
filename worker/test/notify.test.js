import { test, beforeEach } from "node:test";
import assert from "node:assert";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { handleNotify, validateNotify, quarantineFlags, snapshotOf,
  queueNotifyAlerts, NOTIFY_TOPICS } from "../src/notify.js";
import { SERVICES } from "../src/dataset.js";

const CARD_UNKNOWN = SERVICES.find(s => s.has_free_tier && s.card_required == null);
const KNOWN = SERVICES.find(s => s.has_free_tier && s.card_required === false);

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
const nt = (path, body, opts = {}, headers = {}) => handleNotify(new Request(
  "https://w.example" + path, body === undefined ? { headers } : {
    method: "POST", headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body) }), env, opts);
const adminGet = path => nt(path, undefined, {}, { "X-Admin-Secret": "test-secret" });

async function subscribeConfirm(email, service_id, topic, now, locale) {
  const r = await nt("/api/notify/subscribe",
    { email, service_id, topic, consent: true, locale }, { now });
  assert.equal((await r.clone().json()).status, "pending_confirmation");
  const out = (await (await adminGet("/api/notify/outbox")).json()).outbox;
  const mine = out.filter(o => o.to === email && o.kind === "confirm").at(-1);
  const token = new URL(mine.confirm_url).searchParams.get("token");
  const c = await nt("/api/notify/confirm?token=" + token, undefined, { now: now + 60e3 });
  assert.match(await c.text(), /Notification confirmed/);
  return mine;
}
const alerts = () => env.DB.sqlite.prepare(
  "SELECT payload FROM notify_outbox WHERE kind='alert' ORDER BY id").all()
  .map(r => JSON.parse(r.payload));

test("validateNotify: consent, honeypot, service, topic, locale", () => {
  assert.ok(validateNotify({ email: "a@b.co", service_id: KNOWN.id }).error); // no consent
  assert.ok(validateNotify({ email: "a@b.co", service_id: KNOWN.id, consent: true, website: "x" }).error);
  assert.ok(validateNotify({ email: "a@b.co", service_id: "nope", consent: true }).error);
  assert.ok(validateNotify({ email: "a@b.co", service_id: KNOWN.id, consent: true, topic: "spam" }).error);
  assert.ok(validateNotify({ email: "bad", service_id: KNOWN.id, consent: true }).error);
  const v = validateNotify({ email: "A@B.co", service_id: KNOWN.id, consent: true });
  assert.equal(v.email, "a@b.co");
  assert.equal(v.topic, "quarantine_resolution"); // default
  assert.deepEqual(NOTIFY_TOPICS,
    ["quarantine_resolution", "card_unknown", "service_change"]);
});

test("quarantineFlags/snapshotOf mirror the quarantine page rules", () => {
  const now = Date.parse("2026-12-29T00:00:00Z");
  assert.deepEqual(quarantineFlags(null, now), ["removed"]);
  assert.deepEqual(quarantineFlags({ has_free_tier: true, card_required: null,
    expires: null, verified_at: "2026-12-20" }, now),
    ["card_unknown", "expiry_unknown"]);
  assert.deepEqual(quarantineFlags({ has_free_tier: true, card_required: false,
    expires: "shut down 2025-12-31", verified_at: "2026-01-01" }, now),
    ["dead_or_ending", "stale"]);
  assert.deepEqual(quarantineFlags({ has_free_tier: false, card_required: null,
    expires: null, verified_at: "2026-12-20" }, now), []);
  assert.equal(snapshotOf(CARD_UNKNOWN, now).card_required, null);
});

test("double opt-in: throttle, no alert before confirm, unsubscribe deletes", async () => {
  const t0 = Date.parse("2026-12-29T10:00:00Z");
  let r = await nt("/api/notify/subscribe",
    { email: "a@b.co", service_id: CARD_UNKNOWN.id, topic: "card_unknown", consent: true },
    { now: t0 });
  assert.equal((await r.json()).status, "pending_confirmation");
  r = await nt("/api/notify/subscribe",
    { email: "a@b.co", service_id: CARD_UNKNOWN.id, topic: "card_unknown", consent: true },
    { now: t0 + 60e3 });
  assert.equal((await r.json()).throttled, true); // no second confirm mail
  assert.equal(env.DB.sqlite.prepare(
    "SELECT COUNT(*) c FROM notify_outbox WHERE kind='confirm'").get().c, 1);
  r = await nt("/api/notify/outbox"); // admin-only
  assert.equal(r.status, 401);
  // Even if the card becomes known, nothing alerts before confirmation.
  const resolved = { ...CARD_UNKNOWN, card_required: false, verified_at: "2026-12-29" };
  let q = await queueNotifyAlerts(env, { now: t0 + 120e3, services: [resolved], changes: [] });
  assert.equal(q.queued, 0);
  const out = (await (await adminGet("/api/notify/outbox")).json()).outbox;
  const token = new URL(out[0].confirm_url).searchParams.get("token");
  r = await nt("/api/notify/confirm?token=" + token, undefined, { now: t0 + 180e3 });
  assert.match(await r.text(), /Notification confirmed/);
  // Baseline was taken at confirmation from the live dataset (card
  // unknown); the resolved record now alerts exactly once.
  q = await queueNotifyAlerts(env, { now: t0 + 240e3, services: [resolved], changes: [] });
  assert.equal(q.queued, 1);
  q = await queueNotifyAlerts(env, { now: t0 + 300e3, services: [resolved], changes: [] });
  assert.equal(q.queued, 0); // dedupe + baseline advanced
  const [alert] = alerts();
  assert.match(alert.subject, /card requirement now known/);
  assert.match(alert.body, /no card required/);
  assert.equal(alert.list_unsubscribe_post, true);
  // One-click POST via the signed alert link deletes everything.
  const unsub = new URL(alert.unsubscribe_url);
  r = await handleNotify(new Request("https://w.example" + unsub.pathname + unsub.search,
    { method: "POST" }), env, {});
  assert.equal((await r.json()).unsubscribed, true);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM notify_subscribers").get().c, 0);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM notify_outbox").get().c, 0);
});

test("quarantine_resolution + service_change alerts, flagged never alerts", async () => {
  const t0 = Date.parse("2026-12-29T10:00:00Z");
  await subscribeConfirm("q@b.co", CARD_UNKNOWN.id, "quarantine_resolution", t0, "es");
  await subscribeConfirm("c@b.co", KNOWN.id, "service_change", t0);
  // Still quarantined (card unknown): no resolution alert.
  let q = await queueNotifyAlerts(env, { now: t0 + 3600e3, changes: [] });
  assert.equal(q.queued, 0);
  const cleared = { ...CARD_UNKNOWN, card_required: true, expires: "never",
    verified_at: "2026-12-29" };
  const changes = [
    { service_id: KNOWN.id, service: KNOWN.name, date: "2026-12-29",
      summary: "Free quota doubled", source_url: "https://example.com/pricing" },
    { service_id: KNOWN.id, service: KNOWN.name, date: "2026-12-29",
      summary: "UNVERIFIED", type: "flagged", source_url: "https://example.com/" },
    { service_id: KNOWN.id, service: KNOWN.name, date: "2026-12-01",
      summary: "Before confirmation", source_url: "https://example.com/pricing" },
  ];
  q = await queueNotifyAlerts(env,
    { now: t0 + 7200e3, services: [cleared, KNOWN], changes });
  assert.equal(q.queued, 2); // resolution (ES) + one verified change
  q = await queueNotifyAlerts(env,
    { now: t0 + 10800e3, services: [cleared, KNOWN], changes });
  assert.equal(q.queued, 0);
  const bodies = alerts().map(a => a.subject + "\n" + a.body).join("\n---\n");
  assert.match(bodies, /salió de cuarentena/);
  assert.match(bodies, /Free quota doubled/);
  assert.doesNotMatch(bodies, /UNVERIFIED|Before confirmation/);
});

test("stale pending pruned; stats are counts only", async () => {
  const t0 = Date.parse("2026-11-01T10:00:00Z");
  await nt("/api/notify/subscribe",
    { email: "old@b.co", service_id: KNOWN.id, topic: "service_change", consent: true },
    { now: t0 });
  const q = await queueNotifyAlerts(env, { now: t0 + 31 * 86400e3, changes: [] });
  assert.equal(q.subscribers, 0);
  assert.equal(env.DB.sqlite.prepare("SELECT COUNT(*) c FROM notify_subscribers").get().c, 0);
  const stats = await (await adminGet("/api/notify/stats")).json();
  assert.equal(stats.outbox_queued, 0);
  assert.doesNotMatch(JSON.stringify(stats), /old@b\.co/);
});
